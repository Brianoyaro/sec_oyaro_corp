import logging
import re
import unicodedata
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from api.utils.auth import (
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
from api.utils.authentication import (
    SESSION_COOKIE_NAME,
    CurrentSession,
    auth_cookie_secure,
)
from api.utils.config import postgres
from fastapi import APIRouter, Cookie, HTTPException, Response
from psycopg.errors import UniqueViolation

logger = logging.getLogger("platform-api")
router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", status_code=201)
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


@router.post("/verify")
def verify_email(payload: VerifyEmailRequest):
    with postgres() as conn:
        cursor = conn.execute(
            """
            SELECT token.user_id, token.used_at, users.email_verified_at
            FROM email_verification_tokens AS token
            JOIN users ON users.id = token.user_id
            WHERE token.token_hash = %s
              AND token.expires_at > now()
            FOR UPDATE OF token, users
            """,
            (hash_token(payload.token),),
        )
        token_row = cursor.fetchone()
        if token_row is None:
            raise HTTPException(status_code=400, detail="Verification link is invalid or expired")

        if token_row[1] is not None and token_row[2] is None:
            raise HTTPException(status_code=400, detail="Verification link is invalid or expired")

        if token_row[2] is None:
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


@router.get("/session")
def current_session(session: CurrentSession):
    return {
        "status": "authenticated",
        "tenant": {"id": str(session.tenant_id), "name": session.tenant_name},
    }


@router.post("/login")
def login(payload: LoginRequest, response: Response):
    with postgres() as conn:
        cursor = conn.execute(
            """
            SELECT u.id, u.password_hash, u.email_verified_at, u.status, t.id, t.name, t.status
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
        if user_row[6] != "active":
            raise HTTPException(status_code=403, detail="This organization is unavailable")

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
        key=SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        secure=auth_cookie_secure(),
        samesite="lax",
        max_age=12 * 60 * 60,
        path="/",
    )
    return {
        "status": "authenticated",
        "tenant": {"id": str(user_row[4]), "name": user_row[5]},
    }


@router.post("/logout")
def logout(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    if session_token and len(session_token) <= 128:
        with postgres() as conn:
            conn.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = now()
                WHERE token_hash = %s AND revoked_at IS NULL
                """,
                (hash_token(session_token),),
            )

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        secure=auth_cookie_secure(),
        httponly=True,
        samesite="lax",
    )
    return {"status": "signed_out"}
