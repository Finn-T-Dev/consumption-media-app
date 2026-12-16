"""Login, logout, "who am I?" and change-password endpoints.

There is deliberately no sign-up endpoint; see app/cli.py.
"""

import math

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.api.errors import api_error
from app.config import get_settings
from app.login_limit import (
    TooManyAttempts,
    clear_attempts,
    normalise_address,
    start_attempt,
)
from app.models import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, UserResponse
from app.security import (
    DUMMY_PASSWORD_HASH,
    SESSION_COOKIE,
    SESSION_LIFETIME,
    create_session_token,
    hash_password,
    normalise_identifier,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

# The browser only sends the cookie to URLs under this path.
COOKIE_PATH = "/api"


def _set_session_cookie(response: Response, user: User) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        create_session_token(user.id, user.password_hash, settings.jwt_secret),
        max_age=int(SESSION_LIFETIME.total_seconds()),
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


@router.post("/login", response_model=UserResponse)
def login(body: LoginRequest, request: Request, response: Response, db: DbSession) -> User:
    username = normalise_identifier(body.username)
    address = normalise_address(request.client.host if request.client else "unknown")
    try:
        start_attempt(db, username, address)
    except TooManyAttempts as exc:
        seconds = math.ceil(exc.retry_after.total_seconds())
        minutes = math.ceil(seconds / 60)
        raise api_error(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "too_many_attempts",
            "Too many failed logins. "
            f"Please try again in {minutes} minute{'' if minutes == 1 else 's'}.",
            headers={"Retry-After": str(seconds)},
        ) from exc

    user = db.scalar(select(User).where(User.username == username))
    # Always do the slow hash check, even for unknown usernames. Otherwise a fast
    # rejection would reveal which usernames exist.
    password_ok = verify_password(
        body.password, user.password_hash if user else DUMMY_PASSWORD_HASH
    )
    if user is None or not password_ok or not user.is_active:
        raise api_error(
            status.HTTP_401_UNAUTHORIZED,
            "invalid_credentials",
            "Incorrect username or password.",
        )
    clear_attempts(db, username, address)
    db.commit()
    _set_session_cookie(response, user)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Delete the cookie. Works when already logged out, so it never fails."""
    response.delete_cookie(
        SESSION_COOKIE,
        path=COOKIE_PATH,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="strict",
    )


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser) -> User:
    return user


@router.post("/change-password", response_model=UserResponse)
def change_password(
    body: ChangePasswordRequest, response: Response, user: CurrentUser, db: DbSession
) -> User:
    # 400 rather than 401: the session is fine, so the frontend shouldn't log them out.
    if not verify_password(body.current_password, user.password_hash):
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "incorrect_password",
            "Your current password is incorrect.",
        )
    if body.new_password == body.current_password:
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "password_unchanged",
            "Your new password must be different from the current one.",
        )
    user.password_hash = hash_password(body.new_password)
    user.must_change_password = False
    db.commit()
    # The new hash invalidates every existing session; give this browser a fresh one.
    _set_session_cookie(response, user)
    return user
