from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from app import security
from app.api.deps import ReadyUser
from app.cli import create_user, deactivate_user, reset_password
from app.config import get_settings
from app.db import get_db
from app.main import app
from app.models import User

NEW_PASSWORD = "a brand new passphrase"


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db_session
    # https, because the session cookie is Secure and wouldn't be sent back over http.
    yield TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()


@pytest.fixture
def temp_password(db_session: Session) -> str:
    return create_user(db_session, "alice", "alice@example.com", is_admin=False)


def login(client: TestClient, password: str, username: str = "alice") -> Response:
    response: Response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    return response


def change_password(client: TestClient, current: str, new: str = NEW_PASSWORD) -> Response:
    response: Response = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": current, "new_password": new},
    )
    return response


def test_login_sets_protected_cookie_and_returns_user(
    client: TestClient, temp_password: str
) -> None:
    response = login(client, temp_password, username=" Alice ")
    assert response.status_code == 200
    assert response.json() == {
        "id": response.json()["id"],
        "username": "alice",
        "email": "alice@example.com",
        "is_admin": False,
        "must_change_password": True,
    }
    cookie = response.headers["set-cookie"].lower()
    for attribute in ("httponly", "secure", "samesite=strict", "path=/api"):
        assert attribute in cookie
    assert client.get("/api/v1/auth/me").json()["username"] == "alice"


def test_failed_logins_are_indistinguishable(
    client: TestClient, temp_password: str, db_session: Session
) -> None:
    wrong_password = login(client, "wrong")
    unknown_user = login(client, "wrong", username="nobody")
    deactivate_user(db_session, "alice")
    deactivated = login(client, temp_password)

    assert wrong_password.status_code == 401
    assert wrong_password.json()["detail"]["code"] == "invalid_credentials"
    for other in (unknown_user, deactivated):
        assert other.status_code == 401
        assert other.json() == wrong_password.json()
        assert "set-cookie" not in other.headers


def test_me_requires_login(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "not_authenticated"


def test_forged_and_expired_tokens_rejected(
    client: TestClient, temp_password: str, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user_id = login(client, temp_password).json()["id"]
    user = db_session.get(User, user_id)
    assert user is not None

    def status_with(token: str) -> int:
        client.cookies.clear()
        response: Response = client.get(
            "/api/v1/auth/me", headers={"Cookie": f"{security.SESSION_COOKIE}={token}"}
        )
        return response.status_code

    secret = get_settings().jwt_secret
    assert status_with(security.create_session_token(user.id, user.password_hash, secret)) == 200
    assert status_with("garbage") == 401
    forged = security.create_session_token(user.id, user.password_hash, "x" * 40)
    assert status_with(forged) == 401
    monkeypatch.setattr(security, "SESSION_LIFETIME", timedelta(seconds=-1))
    expired = security.create_session_token(user.id, user.password_hash, secret)
    assert status_with(expired) == 401


def test_logout_clears_session(client: TestClient, temp_password: str) -> None:
    login(client, temp_password)
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 204


def test_change_password(client: TestClient, temp_password: str) -> None:
    login(client, temp_password)
    response = change_password(client, temp_password)
    assert response.status_code == 200
    assert response.json()["must_change_password"] is False
    assert client.get("/api/v1/auth/me").status_code == 200  # still logged in
    assert login(client, temp_password).status_code == 401
    assert login(client, NEW_PASSWORD).status_code == 200


def test_change_password_rejects_bad_input(client: TestClient, temp_password: str) -> None:
    assert change_password(client, temp_password).status_code == 401  # not logged in
    login(client, temp_password)

    wrong = change_password(client, "wrong")
    assert (wrong.status_code, wrong.json()["detail"]["code"]) == (400, "incorrect_password")
    same = change_password(client, temp_password, new=temp_password)
    assert (same.status_code, same.json()["detail"]["code"]) == (400, "password_unchanged")
    assert change_password(client, temp_password, new="short").status_code == 422
    assert client.get("/api/v1/auth/me").json()["must_change_password"] is True


def test_changing_password_ends_other_sessions(client: TestClient, temp_password: str) -> None:
    other_browser = TestClient(app, base_url="https://testserver")
    login(other_browser, temp_password)
    login(client, temp_password)
    change_password(client, temp_password)
    assert other_browser.get("/api/v1/auth/me").status_code == 401


def test_admin_reset_and_deactivation_end_sessions(
    client: TestClient, temp_password: str, db_session: Session
) -> None:
    login(client, temp_password)
    new_temp = reset_password(db_session, "alice")
    assert client.get("/api/v1/auth/me").status_code == 401

    login(client, new_temp)
    assert client.get("/api/v1/auth/me").status_code == 200
    deactivate_user(db_session, "alice")
    assert client.get("/api/v1/auth/me").status_code == 401


def test_temporary_password_blocks_normal_endpoints(
    client: TestClient, temp_password: str, db_session: Session
) -> None:
    # A throwaway app with one "normal" endpoint, until real ones exist.
    probe = FastAPI()
    probe.dependency_overrides[get_db] = lambda: db_session

    @probe.get("/api/probe")
    def endpoint(user: ReadyUser) -> str:
        return user.username

    probe_client = TestClient(probe, base_url="https://testserver")
    assert probe_client.get("/api/probe").status_code == 401

    login(client, temp_password)
    probe_client.cookies = client.cookies
    blocked = probe_client.get("/api/probe")
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["code"] == "password_change_required"

    change_password(client, temp_password)
    probe_client.cookies = client.cookies
    assert probe_client.get("/api/probe").json() == "alice"
