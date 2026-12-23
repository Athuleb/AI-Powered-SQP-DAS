"""Password hashing and JWT primitives.

This module only knows about cryptography. Who is allowed to do what lives in
`app/core/permissions.py`, and the FastAPI dependencies that apply both are in
`app/api/deps.py`.
"""

import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings

# bcrypt silently ignores everything past 72 bytes, so reject longer passwords
# instead of letting two different passwords hash identically.
MAX_PASSWORD_BYTES = 72
MIN_PASSWORD_LENGTH = 8


class TokenError(Exception):
    """The token is malformed, has a bad signature, or is missing claims."""


class TokenExpiredError(TokenError):
    """The token was valid but has expired."""


def constant_time_equals(provided: str, expected: str) -> bool:
    """Compare two strings without leaking the expected value through timing."""
    provided_bytes = provided.encode("utf-8")
    expected_bytes = expected.encode("utf-8")
    if len(provided_bytes) != len(expected_bytes):
        return False
    return secrets.compare_digest(provided_bytes, expected_bytes)


def validate_password_strength(password: str) -> str:
    """Return the password if acceptable, otherwise raise ValueError with a user-facing message."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_BYTES} bytes long.")
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        raise ValueError("Password must contain at least one letter and one number.")
    return password


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:  # malformed hash
        return False


# Verified against when the e-mail is unknown, so "no such user" and "wrong
# password" take about the same time and cannot be told apart by timing.
_DUMMY_HASH = hash_password("dummy-password-for-timing-1")


def verify_password_dummy(password: str) -> None:
    verify_password(password, _DUMMY_HASH)


def create_access_token(subject: int | str, expires_delta: timedelta | None = None) -> str:
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {"sub": str(subject), "iat": now, "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> int:
    """Validate `token` and return the user id it was issued for."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],  # never trust the algorithm named in the token
            options={"require": ["sub", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenExpiredError("Token has expired") from exc
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid token") from exc

    if payload.get("type") != "access":
        raise TokenError("Wrong token type")
    try:
        return int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise TokenError("Invalid subject") from exc
