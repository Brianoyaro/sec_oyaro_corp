import os
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException

from api.utils.auth import hash_token
from api.utils.config import postgres

SESSION_COOKIE_NAME = "sec_oyaro_session"


@dataclass(frozen=True)
class AuthenticatedSession:
    user_id: UUID
    tenant_id: UUID
    tenant_name: str
    email: str
    role: str


def auth_cookie_secure() -> bool:
    return os.getenv("AUTH_COOKIE_SECURE", "true").lower() == "true"


def get_current_session(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> AuthenticatedSession:
    if not session_token or len(session_token) > 128:
        raise HTTPException(status_code=401, detail="Authentication required")

    with postgres() as conn:
        cursor = conn.execute(
            """
            SELECT sessions.user_id, users.default_tenant_id, tenants.name, users.email
            FROM auth_sessions AS sessions
            JOIN users ON users.id = sessions.user_id
            JOIN tenants ON tenants.id = users.default_tenant_id
            WHERE sessions.token_hash = %s
              AND sessions.expires_at > now()
              AND sessions.revoked_at IS NULL
              AND users.status = 'active'
              AND users.email_verified_at IS NOT NULL
              AND tenants.status = 'active'
            """,
            (hash_token(session_token),),
        )
        session_row = cursor.fetchone()
        membership_row = None
        if session_row is not None:
            conn.execute(
                "SELECT set_config('app.tenant_id', %s, true)",
                (str(session_row[1]),),
            )
            membership = conn.execute(
                """
                SELECT role FROM memberships
                WHERE user_id = %s AND tenant_id = %s
                """,
                (session_row[0], session_row[1]),
            )
            membership_row = membership.fetchone()

    if session_row is None or membership_row is None:
        raise HTTPException(status_code=401, detail="Session is invalid or expired")

    return AuthenticatedSession(
        user_id=session_row[0],
        tenant_id=session_row[1],
        tenant_name=session_row[2],
        email=session_row[3],
        role=str(membership_row[0]),
    )


CurrentSession = Annotated[AuthenticatedSession, Depends(get_current_session)]
