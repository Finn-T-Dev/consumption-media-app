from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.cli import create_user
from app.main import app
from app.models import MediaItem, Review, ReviewScore, User
from app.providers import ProviderError, ProviderNotFoundError
from app.providers.rawg import get_rawg_client
from app.schemas.games import GameDetails

CATEGORIES = ["gameplay", "systems_design", "audio", "graphics", "overall"]
URL = "/api/v1/games/274755"


class FakeRawg:
    """Knows one game. Counts calls, and can be told to fail."""

    def __init__(self) -> None:
        self.calls = 0
        self.error: Exception | None = None

    def get_details(self, game_id: int) -> GameDetails:
        self.calls += 1
        if self.error:
            raise self.error
        return GameDetails(
            id=game_id,
            name="Hades",
            released=None,
            image_url=None,
            platforms=[],
            genres=[],
            metacritic=None,
            original_name=None,
            description="",
            website=None,
            developers=[],
            publishers=[],
            rawg_rating=None,
            rawg_rating_count=0,
            rawg_url="https://rawg.io/games/hades-2018",
        )


@pytest.fixture
def rawg(client: TestClient) -> FakeRawg:
    fake = FakeRawg()
    app.dependency_overrides[get_rawg_client] = lambda: fake
    return fake


@pytest.fixture
def act_as(client: TestClient, rawg: FakeRawg, db_session: Session) -> Callable[[str], None]:
    """Switch the logged-in user, creating the account if it's new."""

    def switch(username: str) -> None:
        user = db_session.scalar(select(User).where(User.username == username))
        if user is None:
            create_user(db_session, username, f"{username}@example.com", is_admin=False)
            user = db_session.scalars(select(User).where(User.username == username)).one()
            user.must_change_password = False
            db_session.commit()
        app.dependency_overrides[get_current_user] = lambda: user

    return switch


def review(overall: float = 8, **changes: Any) -> dict[str, Any]:
    scores = {key: {"score": 7.5, "text": f"About {key}"} for key in CATEGORIES}
    scores["overall"]["score"] = overall
    return {"would_recommend": True, "hours_played": 12.5, "scores": scores} | changes


ActAs = Callable[[str], None]


def test_requires_login(client: TestClient) -> None:
    assert client.get(f"{URL}/reviews").status_code == 401
    assert client.put(f"{URL}/review", json=review()).status_code == 401
    assert client.delete(f"{URL}/review").status_code == 401
    assert client.get("/api/v1/my-reviews").status_code == 401


def test_game_without_reviews(client: TestClient, act_as: ActAs, rawg: FakeRawg) -> None:
    act_as("alice")
    body = client.get(f"{URL}/reviews").json()
    assert [category["key"] for category in body["categories"]] == CATEGORIES
    assert body["average_score"] is None
    assert body["reviews"] == []
    assert rawg.calls == 0


def test_write_review(client: TestClient, act_as: ActAs, db_session: Session) -> None:
    act_as("alice")
    response = client.put(f"{URL}/review", json=review())
    assert response.status_code == 200
    saved = response.json()
    assert saved["username"] == "alice"
    assert saved["would_recommend"] is True
    assert saved["hours_played"] == 12.5
    assert saved["scores"]["gameplay"] == {"score": 7.5, "text": "About gameplay"}
    db_session.expire_all()  # make sure we read back what the database really holds
    assert client.get(f"{URL}/reviews").json()["reviews"] == [saved]
    assert "email" not in response.text
    item = db_session.scalars(select(MediaItem)).one()
    assert (item.media_type, item.external_id, item.title) == ("game", "274755", "Hades")


def test_saving_again_edits_the_same_review(
    client: TestClient, act_as: ActAs, rawg: FakeRawg, db_session: Session
) -> None:
    act_as("alice")
    first = client.put(f"{URL}/review", json=review()).json()
    rawg.error = ProviderError()  # editing must not depend on RAWG
    changed = review(overall=3, would_recommend=False, hours_played=None)
    second = client.put(f"{URL}/review", json=changed).json()

    assert second["id"] == first["id"]
    assert second["created_at"] == first["created_at"]
    assert second["updated_at"] > first["updated_at"]
    db_session.expire_all()
    [listed] = client.get(f"{URL}/reviews").json()["reviews"]
    assert listed == second
    assert (listed["would_recommend"], listed["hours_played"]) == (False, None)
    assert listed["scores"]["overall"]["score"] == 3


def test_average_and_order(client: TestClient, act_as: ActAs) -> None:
    for username, overall in (("alice", 9), ("bob", 7.5), ("carol", 8)):
        act_as(username)
        client.put(f"{URL}/review", json=review(overall))
    body = client.get(f"{URL}/reviews").json()
    assert body["average_score"] == 8.2
    assert [r["username"] for r in body["reviews"]] == ["carol", "bob", "alice"]
    assert client.get("/api/v1/games/1/reviews").json()["reviews"] == []  # another game


def test_delete_only_removes_own_review(
    client: TestClient, act_as: ActAs, db_session: Session
) -> None:
    act_as("alice")
    client.put(f"{URL}/review", json=review())
    act_as("bob")
    client.put(f"{URL}/review", json=review())
    assert client.delete(f"{URL}/review").status_code == 204
    assert client.delete(f"{URL}/review").status_code == 204  # already gone is fine
    [left] = client.get(f"{URL}/reviews").json()["reviews"]
    assert left["username"] == "alice"
    assert db_session.scalar(select(func.count()).select_from(ReviewScore)) == len(CATEGORIES)


def test_my_reviews(client: TestClient, act_as: ActAs, rawg: FakeRawg) -> None:
    act_as("bob")
    client.put(f"{URL}/review", json=review(2))
    act_as("alice")
    assert client.get("/api/v1/my-reviews").json() == []
    client.put("/api/v1/games/1/review", json=review(6.5))
    client.put("/api/v1/games/2/review", json=review(9, hours_played=None))
    client.put("/api/v1/games/1/review", json=review(7))  # edited last, so listed first

    rawg.error = ProviderError()  # the list must not depend on RAWG
    mine = client.get("/api/v1/my-reviews").json()
    assert [(r["media_id"], r["overall_score"]) for r in mine] == [("1", 7), ("2", 9)]
    assert (
        mine[0].items()
        >= {
            "media_type": "game",
            "title": "Hades",
            "image_url": None,
            "would_recommend": True,
            "hours_played": 12.5,
        }.items()
    )


@pytest.mark.parametrize("score", [-0.5, 10.5, 7.3, None])
def test_rejects_invalid_scores(client: TestClient, act_as: ActAs, score: float | None) -> None:
    act_as("alice")
    body = review()
    body["scores"]["audio"]["score"] = score
    assert client.put(f"{URL}/review", json=body).status_code == 422


def test_rejects_missing_or_unknown_categories(client: TestClient, act_as: ActAs) -> None:
    act_as("alice")
    missing, unknown = review(), review()
    del missing["scores"]["audio"]
    unknown["scores"]["plot"] = {"score": 5, "text": ""}
    for body in (missing, unknown):
        response = client.put(f"{URL}/review", json=body)
        assert response.status_code == 400
        assert response.json()["detail"]["code"] == "wrong_categories"


@pytest.mark.parametrize(
    ("error", "status"), [(ProviderNotFoundError(), 404), (ProviderError(), 502)]
)
def test_first_review_needs_a_real_game(
    client: TestClient, act_as: ActAs, rawg: FakeRawg, error: Exception, status: int
) -> None:
    act_as("alice")
    rawg.error = error
    assert client.put(f"{URL}/review", json=review()).status_code == status
    assert client.get(f"{URL}/reviews").json()["reviews"] == []


def test_database_refuses_second_review(
    client: TestClient, act_as: ActAs, db_session: Session
) -> None:
    act_as("alice")
    client.put(f"{URL}/review", json=review())
    saved = db_session.scalars(select(Review)).one()
    db_session.add(
        Review(user_id=saved.user_id, media_item_id=saved.media_item_id, would_recommend=True)
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
