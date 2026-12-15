"""Shared dependencies: who is making this request, and are they allowed to?

Use `ReadyUser` for normal endpoints. `CurrentUser` also lets in people who still have
a temporary password, so only the auth endpoints should use it.
"""

from typing import Annotated

from fastapi import Cookie, Depends, status
from sqlalchemy.orm import Session

from app.api.errors import api_error
from app.config import get_settings
from app.db import get_db
from app.models import User
from app.security import SESSION_COOKIE, password_fingerprint_matches, read_session_token

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DbSession,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> User:
    """Return the logged-in user, or raise 401."""
    secret = get_settings().jwt_secret
    claims = read_session_token(token, secret) if token else None
    # Load the user every time, so deactivation and password resets apply immediately.
    user = db.get(User, claims.user_id) if claims else None
    if (
        claims is None
        or user is None
        or not user.is_active
        or not password_fingerprint_matches(claims.fingerprint, user.password_hash, secret)
    ):
        raise api_error(status.HTTP_401_UNAUTHORIZED, "not_authenticated", "Please log in.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_ready_user(user: CurrentUser) -> User:
    """Like get_current_user, but raise 403 until a temporary password is replaced."""
    if user.must_change_password:
        raise api_error(
            status.HTTP_403_FORBIDDEN,
            "password_change_required",
            "Choose a new password before continuing.",
        )
    return user


ReadyUser = Annotated[User, Depends(get_ready_user)]
