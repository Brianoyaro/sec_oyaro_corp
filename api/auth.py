import base64
import hashlib
import hmac
import os
import re
import secrets
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

DISPOSABLE_EMAIL_DOMAINS = frozenset(
    {
        "10minutemail.com",
        "dispostable.com",
        "getnada.com",
        "guerrillamail.com",
        "maildrop.cc",
        "mailinator.com",
        "tempmail.com",
        "throwawaymail.com",
        "trashmail.com",
        "yopmail.com",
    }
)
EMAIL_LOCAL_PART = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+$")
PASSWORD_SCRYPT_N = 2**14
PASSWORD_SCRYPT_R = 8
PASSWORD_SCRYPT_P = 1
PASSWORD_MIN_LENGTH = 12


class EmailDeliveryError(Exception):
    pass


class SignupRequest(BaseModel):
    tenant_name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=128)

    @field_validator("tenant_name")
    @classmethod
    def normalize_tenant_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Organization name is required")
        return normalized

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return normalize_email(value)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return normalize_email(value)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=32, max_length=128)


def normalize_email(value: str) -> str:
    email = value.strip()
    if email.count("@") != 1:
        raise ValueError("Enter a valid email address")

    local, domain = email.rsplit("@", 1)
    if (
        not local
        or len(local) > 64
        or not EMAIL_LOCAL_PART.fullmatch(local)
        or local.startswith(".")
        or local.endswith(".")
        or ".." in local
    ):
        raise ValueError("Enter a valid email address")

    try:
        ascii_domain = domain.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise ValueError("Enter a valid email address") from exc

    labels = ascii_domain.split(".")
    if (
        len(ascii_domain) > 253
        or len(labels) < 2
        or any(
            not label
            or len(label) > 63
            or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
            for label in labels
        )
    ):
        raise ValueError("Enter a valid email address")
    return f"{local.lower()}@{ascii_domain}"


def is_disposable_email(email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].lower()
    configured = os.getenv("DISPOSABLE_EMAIL_DOMAINS", "")
    blocked_domains = DISPOSABLE_EMAIL_DOMAINS.union(
        entry.strip().lower().rstrip(".") for entry in configured.split(",") if entry.strip()
    )
    return any(domain == blocked or domain.endswith(f".{blocked}") for blocked in blocked_domains)


def create_verification_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=PASSWORD_SCRYPT_N,
        r=PASSWORD_SCRYPT_R,
        p=PASSWORD_SCRYPT_P,
    )
    return (
        f"scrypt${PASSWORD_SCRYPT_N}${PASSWORD_SCRYPT_R}${PASSWORD_SCRYPT_P}"
        f"${_encode_bytes(salt)}${_encode_bytes(password_hash)}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, n, r, p, salt_value, hash_value = stored_hash.split("$")
        if algorithm != "scrypt":
            return False
        n_value, r_value, p_value = int(n), int(r), int(p)
        if (
            n_value != PASSWORD_SCRYPT_N
            or r_value != PASSWORD_SCRYPT_R
            or p_value != PASSWORD_SCRYPT_P
        ):
            return False
        salt = _decode_bytes(salt_value)
        expected = _decode_bytes(hash_value)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n_value,
            r=r_value,
            p=p_value,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def verification_link(token: str) -> str:
    app_url = os.getenv("PUBLIC_APP_URL", "http://localhost:5173").rstrip("/")
    parsed = urlparse(app_url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or (parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1"})
    ):
        raise EmailDeliveryError("PUBLIC_APP_URL must be HTTPS outside local development")
    return f"{app_url}/verify?token={token}"


def send_verification_email(email: str, token: str) -> None:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", "").strip()
    if not smtp_host or not from_email:
        raise EmailDeliveryError("SMTP_HOST and SMTP_FROM_EMAIL must be configured")

    try:
        sender = normalize_email(from_email)
    except ValueError as exc:
        raise EmailDeliveryError("SMTP_FROM_EMAIL must be a valid email address") from exc

    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    if bool(username) != bool(password):
        raise EmailDeliveryError("SMTP_USERNAME and SMTP_PASSWORD must both be configured")

    message = EmailMessage()
    message["Subject"] = "Verify your Sec Oyaro email"
    message["From"] = sender
    message["To"] = email
    message.set_content(
        "Verify your email address to activate your Sec Oyaro account:\n\n"
        f"{verification_link(token)}\n\n"
        "This link expires in 24 hours. If you did not sign up, you can ignore this email."
    )

    try:
        with smtplib.SMTP(smtp_host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        raise EmailDeliveryError("Unable to deliver the verification email") from exc


def _encode_bytes(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _decode_bytes(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
