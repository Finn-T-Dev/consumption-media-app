"""Password hashing helpers. Plain-text passwords are never stored."""

import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

_hasher = PasswordHasher()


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
