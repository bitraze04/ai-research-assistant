import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.Config import get_settings

_password_hash = PasswordHash.recommended()  # Argon2id


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return _password_hash.verify(password, hashed_password)


# A precomputed hash used to keep login timing similar whether or not the
# email exists, reducing user-enumeration through response times.
_DUMMY_HASH = _password_hash.hash("dummy-password-for-timing")


def verify_dummy_password(password: str) -> None:
    _password_hash.verify(password, _DUMMY_HASH)


MCP_KEY_PREFIX = "rka_"  # makes a leaked key recognisable


def generate_mcp_key() -> str:
    return MCP_KEY_PREFIX + secrets.token_urlsafe(32)


def hash_mcp_key(key: str) -> str:
    """A fast hash is enough: unlike a password, the key is long and random."""
    return hashlib.sha256(key.encode()).hexdigest()


def create_access_token(user_id: uuid.UUID) -> tuple[str, int]:
    """Return a signed JWT for the user and its lifetime in seconds."""
    settings = get_settings()
    expires_in = settings.access_token_expire_minutes * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "type": "access",
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    return token, expires_in


def decode_access_token(token: str) -> uuid.UUID | None:
    """Return the user id from a valid access token, or None if it is invalid."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError:
        return None
    if payload.get("type") != "access":
        return None
    try:
        return uuid.UUID(payload["sub"])
    except (ValueError, TypeError):
        return None
