import hmac
import logging
import os
import re
import time
import unicodedata
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from psycopg.errors import UniqueViolation

from auth import (
    EmailDeliveryError,
    LoginRequest,
    SignupRequest,
    VerifyEmailRequest,
    create_verification_token,
    hash_password,
    hash_token,
    is_disposable_email,
    send_verification_email,
    verify_password,
)
from config import EVENT_STREAM, clickhouse, postgres, redis_client, setting
from event_schema import EventInput
from metrics import HTTP_REQUEST_DURATION, HTTP_REQUESTS
from structured_logging import configure_logging

configure_logging("platform-api")
logger = logging.getLogger("platform-api")

app = FastAPI(title="Platform API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        *filter(None, [os.getenv("UI_ORIGIN")]),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/auth/signup", status_code=201)
def signup(payload: SignupRequest):
    if is_disposable_email(payload.email):
        raise HTTPException(status_code=422, detail="Disposable email addresses are not allowed")

    tenant_id = uuid4()
    slug_prefix = (
        unicodedata.normalize("NFKD", payload.tenant_name)
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )
    slug_prefix = re.sub(r"[^a-z0-9]+", "-", slug_prefix).strip("-") or "workspace"
    slug = f"{slug_prefix[:54]}-{tenant_id.hex[:8]}"
    user_id = uuid4()
    token = create_verification_token()
    expires_at = datetime.now(UTC) + timedelta(hours=24)

    try:
        with postgres() as conn:
            conn.execute(
                """
                INSERT INTO tenants (id, name, slug, plan_code)
                VALUES (%s, %s, %s, 'free')
                """,
                (tenant_id, payload.tenant_name, slug),
            )
            conn.execute(
                """
                INSERT INTO users (id, email, password_hash, default_tenant_id, email_verified_at)
                VALUES (%s, %s, %s, %s, NULL)
                """,
                (user_id, payload.email, hash_password(payload.password), tenant_id),
            )
            conn.execute(
                "SELECT set_config('app.tenant_id', %s, true)",
                (str(tenant_id),),
            )
            conn.execute(
                """
                INSERT INTO memberships (tenant_id, user_id, role)
                VALUES (%s, %s, 'owner')
                """,
                (tenant_id, user_id),
            )
            conn.execute(
                """
                INSERT INTO email_verification_tokens (user_id, token_hash, expires_at)
                VALUES (%s, %s, %s)
                """,
                (user_id, hash_token(token), expires_at),
            )
            send_verification_email(payload.email, token)
    except UniqueViolation as exc:
        raise HTTPException(
            status_code=409, detail="An account with this email already exists"
        ) from exc
    except EmailDeliveryError as exc:
        logger.error("Unable to deliver signup verification email: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Verification email could not be sent; try again later",
        ) from exc

    return {"status": "verification_required"}


@app.post("/api/auth/verify")
def verify_email(payload: VerifyEmailRequest):
    with postgres() as conn:
        cursor = conn.execute(
            """
            UPDATE email_verification_tokens
            SET used_at = now()
            WHERE token_hash = %s
              AND used_at IS NULL
              AND expires_at > now()
            RETURNING user_id
            """,
            (hash_token(payload.token),),
        )
        token_row = cursor.fetchone()
        if token_row is None:
            raise HTTPException(status_code=400, detail="Verification link is invalid or expired")

        conn.execute(
            "UPDATE users SET email_verified_at = now() WHERE id = %s",
            (token_row[0],),
        )
        conn.execute(
            """
            UPDATE email_verification_tokens
            SET used_at = now()
            WHERE user_id = %s AND used_at IS NULL
            """,
            (token_row[0],),
        )

    return {"status": "verified"}


@app.post("/api/auth/login")
def login(payload: LoginRequest, response: Response):
    with postgres() as conn:
        cursor = conn.execute(
            """
            SELECT u.id, u.password_hash, u.email_verified_at, u.status, t.id, t.name
            FROM users u
            LEFT JOIN tenants t ON t.id = u.default_tenant_id
            WHERE u.email = %s
            LIMIT 1
            """,
            (payload.email,),
        )
        user_row = cursor.fetchone()
        if user_row is None or not verify_password(payload.password, user_row[1]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        if user_row[2] is None:
            raise HTTPException(status_code=403, detail="Verify your email before signing in")
        if user_row[3] != "active":
            raise HTTPException(status_code=403, detail="This account is unavailable")
        if user_row[4] is None:
            raise HTTPException(status_code=403, detail="This account has no organization")

        conn.execute(
            "SELECT set_config('app.tenant_id', %s, true)",
            (str(user_row[4]),),
        )
        membership = conn.execute(
            """
            SELECT 1 FROM memberships
            WHERE tenant_id = %s AND user_id = %s AND role = 'owner'
            """,
            (user_row[4], user_row[0]),
        )
        if membership.fetchone() is None:
            raise HTTPException(status_code=403, detail="This account has no owner membership")

        session_token = create_verification_token()
        conn.execute(
            """
            INSERT INTO auth_sessions (token_hash, user_id, expires_at)
            VALUES (%s, %s, %s)
            """,
            (
                hash_token(session_token),
                user_row[0],
                datetime.now(UTC) + timedelta(hours=12),
            ),
        )

    response.set_cookie(
        key="sec_oyaro_session",
        value=session_token,
        httponly=True,
        secure=os.getenv("AUTH_COOKIE_SECURE", "true").lower() == "true",
        samesite="lax",
        max_age=12 * 60 * 60,
        path="/",
    )
    return {
        "status": "authenticated",
        "tenant": {"id": str(user_row[4]), "name": user_row[5]},
    }


@app.middleware("http")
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


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/healthz")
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


@app.get("/")
def root():
    return {"service": "platform-api", "status": "running"}


@app.get("/api/events")
def events():
    try:
        ch = clickhouse()
        result = ch.query(
            "SELECT tenant_id, event_action, ts FROM sec.events ORDER BY ts DESC LIMIT 100"
        )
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


@app.post("/api/events", status_code=202)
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
