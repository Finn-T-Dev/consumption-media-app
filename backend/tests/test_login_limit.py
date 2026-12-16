from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine, delete, func, select, update
from sqlalchemy.orm import Session

from app.cli import create_user, reset_password
from app.login_limit import (
    MAX_FAILURES_PER_ADDRESS,
    MAX_FAILURES_PER_USERNAME,
    WINDOW,
    TooManyAttempts,
    normalise_address,
    start_attempt,
)
from app.main import app
from app.models import LoginAttempt


@pytest.fixture
def password(db_session: Session) -> str:
    return create_user(db_session, "alice", "alice@example.com", is_admin=False)


def login(client: TestClient, password: str = "wrong", username: str = "alice") -> Response:
    response: Response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    return response


def fail(client: TestClient, times: int, username: str = "alice") -> None:
    for _ in range(times):
        assert login(client, username=username).status_code == 401


def count_attempts(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(LoginAttempt)) or 0


def test_blocks_even_the_right_password_after_too_many_failures(
    client: TestClient, password: str
) -> None:
    fail(client, MAX_FAILURES_PER_USERNAME)
    blocked = login(client, password, username=" ALICE ")
    assert blocked.status_code == 429
    assert blocked.json()["detail"]["code"] == "too_many_attempts"
    assert "15 minutes" in blocked.json()["detail"]["message"]
    assert 0 < int(blocked.headers["retry-after"]) <= WINDOW.total_seconds()
    assert "set-cookie" not in blocked.headers


def test_unknown_usernames_are_blocked_the_same_way(client: TestClient) -> None:
    fail(client, MAX_FAILURES_PER_USERNAME, username="nobody")
    assert login(client, username="nobody").status_code == 429


def test_block_ends_on_time_and_retrying_does_not_extend_it(
    client: TestClient, password: str, db_session: Session
) -> None:
    fail(client, MAX_FAILURES_PER_USERNAME)
    for _ in range(3):
        assert login(client, password).status_code == 429
    assert count_attempts(db_session) == MAX_FAILURES_PER_USERNAME

    db_session.execute(update(LoginAttempt).values(attempted_at=datetime.now(UTC) - WINDOW))
    assert login(client, password).status_code == 200
    assert count_attempts(db_session) == 0  # expired rows are tidied away


def test_wait_is_until_the_oldest_counted_failure_expires(
    client: TestClient, password: str, db_session: Session
) -> None:
    fail(client, 1)
    db_session.execute(
        update(LoginAttempt).values(attempted_at=datetime.now(UTC) - timedelta(minutes=14))
    )
    fail(client, MAX_FAILURES_PER_USERNAME - 1)
    assert "in 1 minute." in login(client, password).json()["detail"]["message"]


def test_success_resets_the_count(client: TestClient, password: str) -> None:
    for _ in range(2):
        fail(client, MAX_FAILURES_PER_USERNAME - 1)
        assert login(client, password).status_code == 200


def test_attacker_cannot_lock_the_owner_out_from_elsewhere(
    client: TestClient, password: str
) -> None:
    # Uses the `client` fixture's database override, but a different address.
    attacker = TestClient(app, base_url="https://testserver", client=("203.0.113.9", 1234))
    fail(attacker, MAX_FAILURES_PER_USERNAME)
    assert login(attacker, password).status_code == 429
    assert login(client, password).status_code == 200


def test_address_limit_covers_many_usernames(client: TestClient, password: str) -> None:
    for number in range(MAX_FAILURES_PER_ADDRESS - 1):
        fail(client, 1, username=f"user{number}")
    # Logging in to your own account doesn't wipe your failures on other people's.
    assert login(client, password).status_code == 200
    fail(client, 1, username="another")
    assert login(client, password).status_code == 429


def test_admin_password_reset_lifts_the_block(
    client: TestClient, password: str, db_session: Session
) -> None:
    fail(client, MAX_FAILURES_PER_USERNAME)
    assert login(client, reset_password(db_session, "alice")).status_code == 200


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("203.0.113.9", "203.0.113.9"),
        ("::ffff:203.0.113.9", "203.0.113.9"),
        ("2001:db8:1:2:aaaa::1", "2001:db8:1:2::/64"),
        ("2001:db8:1:2:bbbb::2", "2001:db8:1:2::/64"),
        ("testclient", "testclient"),
    ],
)
def test_normalise_address(host: str, expected: str) -> None:
    assert normalise_address(host) == expected


@pytest.fixture
def clean_attempts(engine: Engine) -> Iterator[None]:
    """For the test below, which needs real commits instead of the usual rollback."""
    yield
    with Session(engine) as session:
        session.execute(delete(LoginAttempt))
        session.commit()


@pytest.mark.usefixtures("clean_attempts")
def test_simultaneous_guesses_cannot_exceed_the_limit(engine: Engine) -> None:
    def attempt(_: int) -> bool:
        with Session(engine) as session:
            try:
                start_attempt(session, "alice", "203.0.113.9")
            except TooManyAttempts:
                return False
            return True

    with ThreadPoolExecutor(max_workers=10) as pool:
        allowed = list(pool.map(attempt, range(30)))
    assert allowed.count(True) == MAX_FAILURES_PER_USERNAME
