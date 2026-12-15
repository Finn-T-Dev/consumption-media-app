"""Game endpoints, tested end to end except that RAWG's replies are canned."""

import json
import logging
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.main import app
from app.models import User
from app.providers.rawg import RawgClient, get_rawg_client

API_KEY = "secret-rawg-key"

HADES: dict[str, Any] = {
    "id": 274755,
    "slug": "hades-2018",
    "name": "Hades",
    "released": "2020-09-17",
    "background_image": "https://media.rawg.io/media/games/1f4/cover.jpg",
    "metacritic": 93,
    "platforms": [{"platform": {"id": 187, "name": "PlayStation 5"}}],
    "parent_platforms": [{"platform": {"id": 2, "name": "PlayStation"}}],
    "genres": [{"id": 51, "name": "Indie"}],
}
HADES_DETAILS = HADES | {
    "name_original": "Hades",
    "description_raw": "Defy the god of the dead.\n",
    "website": "https://www.supergiantgames.com/games/hades/",
    "developers": [{"id": 1, "name": "Supergiant Games"}],
    "publishers": [{"id": 1, "name": "Supergiant Games"}],
    "rating": 4.41,
    "ratings_count": 2134,
}


class FakeRawg:
    """Stands in for RAWG's server: set `reply`, then inspect `request`."""

    def __init__(self) -> None:
        self.reply: Callable[[], httpx.Response] = lambda: httpx.Response(500)
        self.request: httpx.Request | None = None

    def returns(self, body: object, status: int = 200) -> None:
        self.reply = lambda: httpx.Response(status, content=json.dumps(body))

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.request = request
        return self.reply()

    @property
    def params(self) -> dict[str, str]:
        assert self.request is not None
        return dict(self.request.url.params)


@pytest.fixture
def rawg(client: TestClient) -> Iterator[FakeRawg]:
    """A fake RAWG, plus a logged-in user. `client` clears the overrides afterwards."""
    fake = FakeRawg()
    rawg_client = RawgClient(API_KEY, transport=httpx.MockTransport(fake.handle))
    app.dependency_overrides[get_rawg_client] = lambda: rawg_client
    app.dependency_overrides[get_current_user] = lambda: User(
        id=1, username="alice", must_change_password=False
    )
    yield fake


@pytest.mark.parametrize("path", ["", "/filters", "/1"])
def test_requires_login(client: TestClient, path: str) -> None:
    assert client.get(f"/api/v1/games{path}").status_code == 401


def test_search_translates_results(client: TestClient, rawg: FakeRawg) -> None:
    rawg.returns({"count": 41, "next": "https://api.rawg.io/...", "results": [HADES]})
    response = client.get("/api/v1/games", params={"query": " hades "})
    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "id": 274755,
                "name": "Hades",
                "released": "2020-09-17",
                "image_url": "https://media.rawg.io/media/resize/640/-/games/1f4/cover.jpg",
                "platforms": ["PlayStation"],
                "genres": ["Indie"],
                "metacritic": 93,
            }
        ],
        "total": 41,
        "page": 1,
        "page_size": 20,
        "has_next": True,
    }
    assert rawg.params == {"search": "hades", "page": "1", "page_size": "20", "key": API_KEY}


def test_search_passes_on_filters(client: TestClient, rawg: FakeRawg) -> None:
    rawg.returns({"count": 0, "next": None, "results": []})
    response = client.get(
        "/api/v1/games",
        params={
            "query": "zelda",
            "platform": 7,
            "genre": 4,
            "year_from": 2015,
            "year_to": 2020,
            "min_metacritic": 80,
            "sort": "metacritic",
            "page": 2,
        },
    )
    assert response.json()["has_next"] is False
    expected = {
        "search": "zelda",
        "search_exact": "true",
        "parent_platforms": "7",
        "genres": "4",
        "dates": "2015-01-01,2020-12-31",
        "metacritic": "80,100",
        "ordering": "-metacritic",
        "page": "2",
    }
    assert expected.items() <= rawg.params.items()


def test_newest_leaves_out_unreleased_games(client: TestClient, rawg: FakeRawg) -> None:
    rawg.returns({"count": 0, "next": None, "results": []})
    client.get("/api/v1/games", params={"sort": "newest"})
    assert rawg.params["dates"] == f"1950-01-01,{datetime.now(UTC).date().isoformat()}"


def test_search_handles_sparse_games(client: TestClient, rawg: FakeRawg) -> None:
    sparse = {"id": 1, "slug": "x", "name": "X", "genres": None, "metacritic": None}
    rawg.returns({"count": 1, "next": None, "results": [sparse]})
    [item] = client.get("/api/v1/games").json()["items"]
    assert item["platforms"] == item["genres"] == []
    assert item["released"] is item["image_url"] is item["metacritic"] is None


def test_search_rejects_bad_input(client: TestClient, rawg: FakeRawg) -> None:
    backwards = client.get("/api/v1/games", params={"year_from": 2020, "year_to": 2010})
    assert backwards.status_code == 400
    assert backwards.json()["detail"]["code"] == "invalid_year_range"
    assert client.get("/api/v1/games", params={"sort": "nonsense"}).status_code == 422
    assert client.get("/api/v1/games", params={"page": 0}).status_code == 422
    assert rawg.request is None  # none of these used up RAWG quota


def test_details(client: TestClient, rawg: FakeRawg) -> None:
    rawg.returns(HADES_DETAILS)
    response = client.get("/api/v1/games/274755")
    assert response.status_code == 200
    assert rawg.request is not None
    assert rawg.request.url.path == "/api/games/274755"
    game = response.json()
    assert game["platforms"] == ["PlayStation 5"]
    assert game["developers"] == game["publishers"] == ["Supergiant Games"]
    assert game["description"] == "Defy the god of the dead."
    assert game["original_name"] is None  # same as the name, so not worth showing
    assert (game["rawg_rating"], game["rawg_rating_count"]) == (4.41, 2134)
    assert game["rawg_url"] == "https://rawg.io/games/hades-2018"


def test_details_drops_unsafe_links_and_empty_ratings(client: TestClient, rawg: FakeRawg) -> None:
    rawg.returns(
        HADES_DETAILS | {"website": "javascript:alert(1)", "rating": 0, "ratings_count": 0}
    )
    game = client.get("/api/v1/games/274755").json()
    assert game["website"] is None
    assert game["rawg_rating"] is None


def test_not_found(client: TestClient, rawg: FakeRawg) -> None:
    rawg.returns({"detail": "Not found."}, status=404)
    game = client.get("/api/v1/games/999")
    assert (game.status_code, game.json()["detail"]["code"]) == (404, "game_not_found")
    page = client.get("/api/v1/games", params={"page": 9999})
    assert (page.status_code, page.json()["detail"]["code"]) == (404, "page_not_found")


def _timeout() -> httpx.Response:
    raise httpx.ReadTimeout(f"timed out: ?key={API_KEY}")


@pytest.mark.parametrize(
    "reply",
    [
        _timeout,
        lambda: httpx.Response(401, text="bad key"),
        lambda: httpx.Response(200, text="<html>maintenance</html>"),
    ],
)
def test_rawg_problems_give_502_without_leaking_the_key(
    client: TestClient,
    rawg: FakeRawg,
    caplog: pytest.LogCaptureFixture,
    reply: Callable[[], httpx.Response],
) -> None:
    rawg.reply = reply
    with caplog.at_level(logging.WARNING):
        response = client.get("/api/v1/games/1")
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "game_database_unavailable"
    assert "RAWG" in caplog.text
    assert API_KEY not in response.text + caplog.text


def test_filters(client: TestClient, rawg: FakeRawg) -> None:
    filters = client.get("/api/v1/games/filters").json()
    assert {"id": 7, "name": "Nintendo"} in filters["platforms"]
    assert {"id": 5, "name": "RPG"} in filters["genres"]
