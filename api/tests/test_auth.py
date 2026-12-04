import importlib
import sys
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

auth = importlib.import_module("auth")
authentication = importlib.import_module("authentication")
main = importlib.import_module("main")
auth_routes = importlib.import_module("routers.auth")
client = TestClient(main.app)


class Cursor:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class AuthConnection:
    def __init__(
        self,
        *,
        token_user_id=None,
        token_used_at=None,
        email_verified_at=None,
        session_row=None,
        membership_role="owner",
        login_row=None,
        duplicate_email=False,
        owner_membership=True,
    ):
        self.statements = []
        self.token_user_id = token_user_id
        self.token_used_at = token_used_at
        self.email_verified_at = email_verified_at
        self.session_row = session_row
        self.membership_role = membership_role
        self.login_row = login_row
        self.duplicate_email = duplicate_email
        self.owner_membership = owner_membership
        self.exit_exception = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.exit_exception = exc_type
        return False

    def execute(self, query, params=()):
        self.statements.append((query, params))
        if self.duplicate_email and "INSERT INTO users" in query:
            from psycopg.errors import UniqueViolation

            raise UniqueViolation("duplicate email")
        if "FROM email_verification_tokens AS token" in query:
            if self.token_user_id is None:
                return Cursor()
            return Cursor((self.token_user_id, self.token_used_at, self.email_verified_at))
        if "FROM auth_sessions AS sessions" in query:
            return Cursor(self.session_row)
        if "SELECT role FROM memberships" in query:
            return Cursor((self.membership_role,) if self.membership_role else None)
        if "SELECT u.id, u.password_hash" in query:
            return Cursor(self.login_row)
        if "SELECT 1 FROM memberships" in query:
            return Cursor((1,) if self.owner_membership else None)
        return Cursor()


def test_signup_request_normalizes_email_and_rejects_bad_addresses():
    request = auth.SignupRequest(
        tenant_name=" Oyaro Labs ",
        email="Owner@Example.COM",
        password="a long test passphrase",  # pragma: allowlist secret
    )

    assert request.tenant_name == "Oyaro Labs"
    assert request.email == "owner@example.com"
    with pytest.raises(ValidationError):
        auth.SignupRequest(
            tenant_name="Oyaro Labs",
            email="not-an-email",
            password="a long test passphrase",  # pragma: allowlist secret
        )


@pytest.mark.parametrize(
    "email",
    [
        "owner@mailinator.com",
        "owner@sub.yopmail.com",
        "owner@10minutemail.com",
    ],
)
def test_disposable_email_domains_are_rejected(email):
    assert auth.is_disposable_email(email)


def test_configured_disposable_domain_is_rejected(monkeypatch):
    monkeypatch.setenv("DISPOSABLE_EMAIL_DOMAINS", "throwaway.example, temp.example")

    assert auth.is_disposable_email("owner@temp.example")


def test_verification_email_uses_starttls_and_public_verification_url(monkeypatch):
    class FakeSMTP:
        message: EmailMessage | None = None
        secured = False

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def starttls(self, context):
            self.secured = context is not None

        def login(self, username, password):
            self.credentials = (username, password)

        def send_message(self, message: EmailMessage) -> None:
            self.message = message

    smtp = FakeSMTP()
    monkeypatch.setattr(auth.smtplib, "SMTP", lambda *_args, **_kwargs: smtp)
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "mailer")
    monkeypatch.setenv("SMTP_PASSWORD", "smtp-password")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "alerts@example.com")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://app.example.com")

    auth.send_verification_email("owner@example.com", "verification-token")

    assert smtp.secured
    assert smtp.credentials == ("mailer", "smtp-password")
    assert smtp.message is not None
    assert smtp.message["To"] == "owner@example.com"
    assert "https://app.example.com/verify?token=verification-token" in smtp.message.get_content()


def test_verification_email_requires_smtp_configuration(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_FROM_EMAIL", raising=False)

    with pytest.raises(auth.EmailDeliveryError, match="SMTP_HOST"):
        auth.send_verification_email("owner@example.com", "verification-token")


def test_verification_url_requires_https_outside_local_development(monkeypatch):
    monkeypatch.setenv("PUBLIC_APP_URL", "http://app.example.com")

    with pytest.raises(auth.EmailDeliveryError, match="HTTPS"):
        auth.verification_link("verification-token")


def test_password_hash_is_salted_and_verifies_without_storing_plaintext():
    password = "a long test passphrase"  # pragma: allowlist secret
    first_hash = auth.hash_password(password)
    second_hash = auth.hash_password(password)

    assert first_hash != second_hash
    assert password not in first_hash
    assert auth.verify_password(password, first_hash)
    assert not auth.verify_password("another passphrase", first_hash)
    assert not auth.verify_password(password, "invalid-hash")


def test_signup_creates_free_tenant_owner_and_hashed_expiring_email_token(monkeypatch):
    connection = AuthConnection()
    sent = []
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)
    monkeypatch.setattr(
        auth_routes, "send_verification_email", lambda email, token: sent.append((email, token))
    )

    response = client.post(
        "/api/auth/signup",
        json={
            "tenant_name": "Oyaro Labs",
            "email": "Owner@example.com",
            "password": "a long test passphrase",  # pragma: allowlist secret
        },
    )

    assert response.status_code == 201
    assert response.json() == {"status": "verification_required"}
    tenant_sql, tenant_params = connection.statements[0]
    user_sql, user_params = connection.statements[1]
    context_sql, context_params = connection.statements[2]
    membership_sql, membership_params = connection.statements[3]
    token_sql, token_params = connection.statements[4]
    assert "VALUES (%s, %s, %s, 'free')" in tenant_sql
    assert tenant_params[1] == "Oyaro Labs"
    assert "email_verified_at" in user_sql
    assert user_params[1] == "owner@example.com"
    assert user_params[2] != "a long test passphrase"
    assert "default_tenant_id" in user_sql and user_params[3] == tenant_params[0]
    assert "set_config('app.tenant_id'" in context_sql and context_params == (
        str(tenant_params[0]),
    )
    assert "role)" in membership_sql and len(membership_params) == 2
    assert "token_hash" in token_sql
    assert token_params[1] == auth.hash_token(sent[0][1])
    assert token_params[1] != sent[0][1].encode()
    assert token_params[2] > datetime.now(UTC) + timedelta(hours=23)
    assert sent[0][0] == "owner@example.com"


def test_signup_rejects_disposable_domain_before_database_access(monkeypatch):
    monkeypatch.setattr(
        auth_routes, "postgres", lambda: pytest.fail("database must not be accessed")
    )
    monkeypatch.setattr(auth_routes, "send_verification_email", lambda *_: None)

    response = client.post(
        "/api/auth/signup",
        json={
            "tenant_name": "Oyaro Labs",
            "email": "owner@mailinator.com",
            "password": "a long test passphrase",  # pragma: allowlist secret
        },
    )

    assert response.status_code == 422
    assert "Disposable" in response.json()["detail"]


def test_signup_rejects_duplicate_email(monkeypatch):
    connection = AuthConnection(duplicate_email=True)
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)
    monkeypatch.setattr(auth_routes, "send_verification_email", lambda *_: None)

    response = client.post(
        "/api/auth/signup",
        json={
            "tenant_name": "Oyaro Labs",
            "email": "owner@example.com",
            "password": "a long test passphrase",  # pragma: allowlist secret
        },
    )

    assert response.status_code == 409
    assert connection.exit_exception is not None


def test_signup_rolls_back_if_verification_email_cannot_be_sent(monkeypatch):
    connection = AuthConnection()
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)
    monkeypatch.setattr(
        auth_routes,
        "send_verification_email",
        lambda *_: (_ for _ in ()).throw(auth.EmailDeliveryError("SMTP unavailable")),
    )

    response = client.post(
        "/api/auth/signup",
        json={
            "tenant_name": "Oyaro Labs",
            "email": "owner@example.com",
            "password": "a long test passphrase",  # pragma: allowlist secret
        },
    )

    assert response.status_code == 503
    assert connection.exit_exception is not None


def test_verify_email_only_uses_unexpired_unused_tokens(monkeypatch):
    connection = AuthConnection(token_user_id="user-id")
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)
    token = auth.create_verification_token()

    response = client.post("/api/auth/verify", json={"token": token})

    assert response.status_code == 200
    assert response.json() == {"status": "verified"}
    select_token_sql, select_token_params = connection.statements[0]
    assert "expires_at > now()" in select_token_sql
    assert "FOR UPDATE OF token, users" in select_token_sql
    assert select_token_params == (auth.hash_token(token),)
    assert any("UPDATE users SET email_verified_at" in sql for sql, _ in connection.statements)


def test_verify_email_is_idempotent_for_a_previously_verified_token(monkeypatch):
    connection = AuthConnection(
        token_user_id="user-id",
        token_used_at=datetime.now(UTC),
        email_verified_at=datetime.now(UTC),
    )
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)

    response = client.post(
        "/api/auth/verify",
        json={"token": auth.create_verification_token()},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "verified"}
    assert not any("UPDATE users SET email_verified_at" in sql for sql, _ in connection.statements)


def test_verify_email_rejects_used_token_if_user_is_not_verified(monkeypatch):
    connection = AuthConnection(token_user_id="user-id", token_used_at=datetime.now(UTC))
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)

    response = client.post(
        "/api/auth/verify",
        json={"token": auth.create_verification_token()},
    )

    assert response.status_code == 400


def test_verify_email_rejects_invalid_or_expired_token(monkeypatch):
    monkeypatch.setattr(auth_routes, "postgres", lambda: AuthConnection())

    response = client.post("/api/auth/verify", json={"token": auth.create_verification_token()})

    assert response.status_code == 400


def test_login_is_blocked_until_owner_email_is_verified(monkeypatch):
    connection = AuthConnection(
        login_row=(
            "user-id",
            auth.hash_password("a long test passphrase"),
            None,
            "active",
            "tenant-id",
            "Oyaro",
            "active",
        )
    )
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "owner@example.com",
            "password": "a long test passphrase",  # pragma: allowlist secret
        },  # pragma: allowlist secret
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Verify your email before signing in"
    assert not any(
        "INSERT INTO auth_sessions" in statement for statement, _ in connection.statements
    )


def test_login_creates_hashed_session_for_verified_user(monkeypatch):
    connection = AuthConnection(
        login_row=(
            "user-id",
            auth.hash_password("a long test passphrase"),
            datetime.now(UTC),
            "active",
            "tenant-id",
            "Oyaro",
            "active",
        )
    )
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "true")

    response = client.post(
        "/api/auth/login",
        json={
            "email": "owner@example.com",
            "password": "a long test passphrase",  # pragma: allowlist secret
        },
    )

    assert response.status_code == 200
    assert response.json()["tenant"] == {"id": "tenant-id", "name": "Oyaro"}
    assert response.cookies.get("sec_oyaro_session")
    set_cookie = response.headers["set-cookie"]
    assert "httponly" in set_cookie.lower()
    assert "secure" in set_cookie.lower()
    assert "samesite=lax" in set_cookie.lower()
    assert "max-age=43200" in set_cookie.lower()
    session_sql, session_params = connection.statements[-1]
    assert "INSERT INTO auth_sessions" in session_sql
    assert session_params[0] == auth.hash_token(response.cookies["sec_oyaro_session"])


def test_login_requires_an_owner_membership_in_the_default_tenant(monkeypatch):
    connection = AuthConnection(
        login_row=(
            "user-id",
            auth.hash_password("a long test passphrase"),
            datetime.now(UTC),
            "active",
            "tenant-id",
            "Oyaro",
            "active",
        ),
        owner_membership=False,
    )
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "owner@example.com",
            "password": "a long test passphrase",  # pragma: allowlist secret
        },  # pragma: allowlist secret
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "This account has no owner membership"
    assert not any(
        "INSERT INTO auth_sessions" in statement for statement, _ in connection.statements
    )


def test_session_endpoint_validates_cookie_and_returns_current_tenant(monkeypatch):
    user_id = uuid4()
    tenant_id = uuid4()
    token = auth.create_verification_token()
    connection = AuthConnection(session_row=(user_id, tenant_id, "Oyaro Labs", "owner@example.com"))
    monkeypatch.setattr(authentication, "postgres", lambda: connection)
    client.cookies.clear()
    client.cookies.set(authentication.SESSION_COOKIE_NAME, token)

    response = client.get("/api/auth/session")
    client.cookies.clear()

    assert response.status_code == 200
    assert response.json() == {
        "status": "authenticated",
        "tenant": {"id": str(tenant_id), "name": "Oyaro Labs"},
    }
    session_sql, session_params = connection.statements[0]
    assert "sessions.expires_at > now()" in session_sql
    assert "sessions.revoked_at IS NULL" in session_sql
    assert "users.status = 'active'" in session_sql
    assert session_params == (auth.hash_token(token),)
    tenant_context_sql, tenant_context_params = connection.statements[1]
    assert "set_config('app.tenant_id'" in tenant_context_sql
    assert tenant_context_params == (str(tenant_id),)
    membership_sql, membership_params = connection.statements[2]
    assert "SELECT role FROM memberships" in membership_sql
    assert membership_params == (user_id, tenant_id)


def test_session_endpoint_rejects_missing_or_unrecognized_cookie(monkeypatch):
    monkeypatch.setattr(authentication, "postgres", lambda: AuthConnection())
    client.cookies.clear()

    missing_cookie = client.get("/api/auth/session")
    client.cookies.set(authentication.SESSION_COOKIE_NAME, auth.create_verification_token())
    unknown_cookie = client.get("/api/auth/session")
    client.cookies.clear()

    assert missing_cookie.status_code == 401
    assert unknown_cookie.status_code == 401


def test_session_endpoint_rejects_user_without_membership(monkeypatch):
    connection = AuthConnection(
        session_row=(uuid4(), uuid4(), "Oyaro Labs", "owner@example.com"),
        membership_role=None,
    )
    token = auth.create_verification_token()
    monkeypatch.setattr(authentication, "postgres", lambda: connection)
    client.cookies.clear()
    client.cookies.set(authentication.SESSION_COOKIE_NAME, token)

    response = client.get("/api/auth/session")
    client.cookies.clear()

    assert response.status_code == 401


def test_logout_revokes_session_and_deletes_cookie(monkeypatch):
    connection = AuthConnection()
    token = auth.create_verification_token()
    monkeypatch.setattr(auth_routes, "postgres", lambda: connection)
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "false")
    client.cookies.clear()
    client.cookies.set(authentication.SESSION_COOKIE_NAME, token)

    response = client.post("/api/auth/logout")
    client.cookies.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "signed_out"}
    logout_sql, logout_params = connection.statements[0]
    assert "UPDATE auth_sessions" in logout_sql
    assert logout_params == (auth.hash_token(token),)
    assert "max-age=0" in response.headers["set-cookie"].lower()
