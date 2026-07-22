import base64
import binascii
import hashlib
import hmac
import json
import os
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.config import settings


PASSWORD_HASH_ITERATIONS = 260_000
PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"
TOKEN_ALGORITHM = "HS256"


class InvalidTokenError(Exception):
    pass


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _base64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    return "$".join(
        [
            PASSWORD_HASH_ALGORITHM,
            str(PASSWORD_HASH_ITERATIONS),
            _base64url_encode(salt),
            _base64url_encode(password_hash),
        ]
    )


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt_text, expected_text = password_hash.split("$", 3)
        if algorithm != PASSWORD_HASH_ALGORITHM:
            return False

        iterations = int(iterations_text)
        salt = _base64url_decode(salt_text)
        expected_hash = _base64url_decode(expected_text)
    except (AttributeError, ValueError, TypeError, binascii.Error):
        return False

    actual_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_hash, expected_hash)


def _sign(message: str) -> str:
    signature = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        message.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return _base64url_encode(signature)


def create_access_token(
    subject: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    now = datetime.now(UTC)
    expires_at = now + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    header = {"alg": TOKEN_ALGORITHM, "typ": "JWT"}
    payload = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    header_text = _base64url_encode(json.dumps(header, separators=(",", ":")).encode())
    payload_text = _base64url_encode(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{header_text}.{payload_text}"
    return f"{signing_input}.{_sign(signing_input)}"


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        header_text, payload_text, signature = token.split(".", 2)
        signing_input = f"{header_text}.{payload_text}"
        if not hmac.compare_digest(_sign(signing_input), signature):
            raise InvalidTokenError("Invalid token signature.")

        header = json.loads(_base64url_decode(header_text))
        payload = json.loads(_base64url_decode(payload_text))
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError, binascii.Error):
        raise InvalidTokenError("Invalid token format.") from None

    if not isinstance(header, dict) or not isinstance(payload, dict):
        raise InvalidTokenError("Invalid token payload.")

    if header.get("alg") != TOKEN_ALGORITHM:
        raise InvalidTokenError("Unsupported token algorithm.")

    expires_at = payload.get("exp")
    if not isinstance(expires_at, int):
        raise InvalidTokenError("Token is missing an expiry.")

    if datetime.now(UTC).timestamp() >= expires_at:
        raise InvalidTokenError("Token has expired.")

    return payload
