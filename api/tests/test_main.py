import importlib
import sys
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

main = importlib.import_module("main")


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

    def query(self, query):
        if query == "SELECT 1":
            return object()

        class Result:
            result_rows = self.rows

        return Result()

    def close(self):
        return None


class RedisClient:
    def ping(self):
        return True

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
    rows = [
        ("demo-tenant-001", "user.signup", datetime(2026, 12, 2, 10, tzinfo=UTC)),
    ]
    monkeypatch.setattr(main, "clickhouse", lambda: ClickHouseClient(rows))

    response = client.get("/api/events")

    assert response.status_code == 200
    assert response.json() == [
        {
            "tenant_id": "demo-tenant-001",
            "event_name": "user.signup",
            "event_time": "2026-12-02T10:00:00+00:00",
        }
    ]
