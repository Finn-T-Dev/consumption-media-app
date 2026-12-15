"""Password hashing and signed session tokens. Plain-text passwords are never stored."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

SESSION_COOKIE = "session"
SESSION_LIFETIME = timedelta(days=7)
_JWT_ALGORITHM = "HS256"

_hasher = PasswordHasher()


def normalise_identifier(value: str) -> str:
    """Usernames and emails are stored trimmed and lower-case, so compare them that way."""
    return value.strip().lower()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def generate_temporary_password() -> str:
    """Random one-time password (~16 URL-safe characters) for new/reset accounts."""
    return secrets.token_urlsafe(12)


# Checked when a username doesn't exist, so login takes equally long either way.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


@dataclass(frozen=True)
class SessionClaims:
    user_id: int
    fingerprint: str


def _password_fingerprint(password_hash: str, secret: str) -> str:
    """Short value that changes whenever the stored password hash changes."""
    return hmac.new(secret.encode(), password_hash.encode(), hashlib.sha256).hexdigest()


def password_fingerprint_matches(fingerprint: str, password_hash: str, secret: str) -> bool:
    return hmac.compare_digest(fingerprint, _password_fingerprint(password_hash, secret))


def create_session_token(user_id: int, password_hash: str, secret: str) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(UTC) + SESSION_LIFETIME,
        "pwf": _password_fingerprint(password_hash, secret),
    }
    return jwt.encode(payload, secret, algorithm=_JWT_ALGORITHM)


def read_session_token(token: str, secret: str) -> SessionClaims | None:
    """Return the token's claims, or None if it is forged, expired or malformed."""
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[_JWT_ALGORITHM],
            options={"require": ["sub", "exp", "pwf"]},
        )
        return SessionClaims(user_id=int(payload["sub"]), fingerprint=str(payload["pwf"]))
    except (jwt.InvalidTokenError, ValueError):
        return None
