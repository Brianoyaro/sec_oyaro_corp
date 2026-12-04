import importlib
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

authentication = importlib.import_module("authentication")
main = importlib.import_module("main")
auth_routes = importlib.import_module("routers.auth")


client = TestClient(main.app)


class PostgresConnection:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query):
        assert query == "SELECT 1"


class ClickHouseClient:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.queries = []

    def query(self, query, parameters=None):
        self.queries.append((query, parameters))
        if query == "SELECT 1":
            return object()

        class Result:
            result_rows = self.rows

        return Result()

    def close(self):
        return None


class RedisClient:
    def __init__(self):
        self.added = []

    def ping(self):
        return True

    def xadd(self, stream, fields):
        self.added.append((stream, fields))
        return "1740000000000-0"

    def close(self):
        return None


def test_root_returns_running_status():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"service": "platform-api", "status": "running"}


def test_healthz_returns_healthy_when_dependencies_are_available(monkeypatch):
    monkeypatch.setattr(main, "postgres", lambda: PostgresConnection())
    monkeypatch.setattr(main, "clickhouse", lambda: ClickHouseClient())
    monkeypatch.setattr(main, "redis_client", lambda: RedisClient())

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_healthz_returns_503_when_dependency_is_unavailable(monkeypatch):
    def unavailable_postgres():
        raise ConnectionError("database unavailable")

    monkeypatch.setattr(main, "postgres", unavailable_postgres)

    response = client.get("/healthz")

    assert response.status_code == 503
    assert response.json() == {"detail": "A dependency is unavailable"}


def test_events_returns_clickhouse_rows(monkeypatch):
    tenant_id = UUID("b1c8b7b0-cf68-5f95-ae8a-50aef5dd8e31")
    session = authentication.AuthenticatedSession(
        user_id=UUID("c1c8b7b0-cf68-5f95-ae8a-50aef5dd8e31"),
        tenant_id=tenant_id,
        tenant_name="Oyaro Labs",
        email="owner@example.com",
        role="owner",
    )
    monkeypatch.setitem(
        main.fastapi_app.dependency_overrides,
        authentication.get_current_session,
        lambda: session,
    )
    rows = [
        (tenant_id, "user.signup", datetime(2026, 12, 2, 10, tzinfo=UTC)),
    ]
    clickhouse_client = ClickHouseClient(rows)
    monkeypatch.setattr(main, "clickhouse", lambda: clickhouse_client)

    response = client.get("/api/events")

    assert response.status_code == 200
    query, parameters = clickhouse_client.queries[0]
    assert "WHERE tenant_id = {tenant_id:UUID}" in query
    assert parameters == {"tenant_id": str(tenant_id)}
    assert response.json() == [
        {
            "tenant_id": str(tenant_id),
            "event_name": "user.signup",
            "event_time": "2026-12-02T10:00:00+00:00",
        }
    ]


def test_events_requires_a_valid_session():
    response = client.get("/api/events")

    assert response.status_code == 401


def test_metrics_endpoint_exposes_http_metrics():
    client.get("/")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert main.HTTP_REQUESTS.labels("GET", "/", "200")._value.get() > 0


def test_cors_preflight_allows_the_vite_development_origin():
    response = client.options(
        "/api/auth/signup",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_header_is_preserved_when_signup_dependencies_raise(monkeypatch):
    def unavailable_database():
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(auth_routes, "postgres", unavailable_database)
    api_client = TestClient(main.app, raise_server_exceptions=False)

    response = api_client.post(
        "/api/auth/signup",
        headers={"Origin": "http://localhost:5173"},
        json={
            "tenant_name": "Example",
            "email": "owner@example.com",
            "password": "a long enough test password",  # pragma: allowlist secret
        },
    )

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_enqueue_event_requires_valid_bearer_token(monkeypatch):
    monkeypatch.setenv("EVENT_INGEST_TOKEN", "test-token")
    redis = RedisClient()
    monkeypatch.setattr(main, "redis_client", lambda: redis)
    event = {
        "tenant_id": "b1c8b7b0-cf68-5f95-ae8a-50aef5dd8e31",
        "host_id": "c1c8b7b0-cf68-5f95-ae8a-50aef5dd8e31",
        "ts": "2026-12-02T10:00:00Z",
        "source": "test",
        "event_category": "authentication",
        "event_action": "user.login",
        "outcome": "success",
    }

    rejected = client.post("/api/events", json=event)
    missing_scheme = client.post(
        "/api/events",
        json=event,
        headers={"Authorization": "test-token"},
    )
    accepted = client.post(
        "/api/events",
        json=event,
        headers={"Authorization": "Bearer test-token"},
    )

    assert rejected.status_code == 401
    assert missing_scheme.status_code == 401
    assert len(redis.added) == 1
    assert redis.added[0][0] == "platform:events"
    assert accepted.status_code == 202
    assert accepted.json()["status"] == "queued"
