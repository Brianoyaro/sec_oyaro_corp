import hmac
import logging
import os
import time
from uuid import uuid4

from api.routers.auth import router as auth_router
from api.schema.event_schema import EventInput
from api.services.structured_logging import configure_logging
from api.utils.authentication import CurrentSession
from api.utils.config import EVENT_STREAM, clickhouse, postgres, redis_client, setting
from api.utils.metrics import HTTP_REQUEST_DURATION, HTTP_REQUESTS
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

configure_logging("platform-api")
logger = logging.getLogger("platform-api")

fastapi_app = FastAPI(title="Platform API", version="1.0.0")
fastapi_app.include_router(auth_router)


@fastapi_app.middleware("http")
async def observe_http(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    started_at = time.perf_counter()
    request_id = str(uuid4())
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        duration = time.perf_counter() - started_at
        route = request.scope.get("route")
        route_name = getattr(route, "path", "unmatched")
        HTTP_REQUESTS.labels(request.method, route_name, str(status_code)).inc()
        HTTP_REQUEST_DURATION.labels(request.method, route_name).observe(duration)
        logger.info(
            "request completed",
            extra={
                "service": "platform-api",
                "request_id": request_id,
                "method": request.method,
                "route": route_name,
                "status_code": status_code,
                "duration_ms": round(duration * 1000, 3),
            },
        )


@fastapi_app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@fastapi_app.get("/healthz")
def health():
    # Todo: Add prometheus metrics for dependency health checks
    try:
        with postgres() as conn:
            conn.execute("SELECT 1")

        ch = clickhouse()
        ch.query("SELECT 1")
        ch.close()

        r = redis_client()
        r.ping()
        r.close()

        return {"status": "healthy"}
    except Exception as exc:
        logger.exception("dependency health check failed")
        raise HTTPException(
            status_code=503,
            detail="A dependency is unavailable",
        ) from exc


@fastapi_app.get("/")
def root():
    return {"service": "platform-api", "status": "running"}


@fastapi_app.get("/api/events")
def events(session: CurrentSession):
    try:
        ch = clickhouse()
        try:
            result = ch.query(
                """
                SELECT tenant_id, event_action, ts
                FROM sec.events
                WHERE tenant_id = {tenant_id:UUID}
                ORDER BY ts DESC
                LIMIT 100
                """,
                parameters={"tenant_id": str(session.tenant_id)},
            )
        finally:
            ch.close()

        return [
            {
                "tenant_id": str(row[0]),
                "event_name": row[1],
                "event_time": row[2].isoformat(),
            }
            for row in result.result_rows
        ]
    except Exception as exc:
        logger.exception("ClickHouse event query failed")
        raise HTTPException(status_code=503, detail="Unable to fetch events") from exc


@fastapi_app.post("/api/events", status_code=202)
def enqueue_event(
    event: EventInput,
    authorization: str | None = Header(default=None),
):
    expected_token = setting("EVENT_INGEST_TOKEN")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid event ingestion credentials")
    supplied_token = authorization.removeprefix("Bearer ").strip()
    if not supplied_token or not hmac.compare_digest(supplied_token, expected_token):
        raise HTTPException(status_code=401, detail="Invalid event ingestion credentials")

    redis_conn = redis_client()
    try:
        queue_id = redis_conn.xadd(
            EVENT_STREAM,
            {"payload": event.model_dump_json()},
        )
    except Exception as exc:
        logger.exception("Failed to enqueue event")
        raise HTTPException(status_code=503, detail="Event queue is unavailable") from exc
    finally:
        redis_conn.close()

    return {
        "status": "queued",
        "event_id": str(event.event_id),
        "queue_id": queue_id,
    }


allowed_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:5175",
]
if configured_origin := os.getenv("UI_ORIGIN"):
    allowed_origins.extend(
        origin.strip().rstrip("/") for origin in configured_origin.split(",") if origin.strip()
    )

# Wrap the entire FastAPI app so even unhandled 500 responses carry CORS headers.
app = CORSMiddleware(
    app=fastapi_app,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
