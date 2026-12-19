"""Movie endpoints and reviews, tested end to end except that TMDB's replies are canned."""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.cli import create_user
from app.main import app
from app.models import MediaItem, User
from app.providers.tmdb import TmdbClient, get_tmdb_client
from tests.fakes import FakeService

API_KEY = "secret-tmdb-key"
REVIEW_URL = "/api/v1/movies/27205/review"
CATEGORIES = ["cinematography", "plot", "dialogue", "enjoyment", "overall"]

INCEPTION: dict[str, Any] = {
    "id": 27205,
    "title": "Inception",
    "original_title": "Inception",
    "release_date": "2010-07-15",
    "poster_path": "/poster.jpg",
    "backdrop_path": "/backdrop.jpg",
    "vote_average": 8.373,
    "vote_count": 41038,
}
INCEPTION_RESULT = INCEPTION | {"genre_ids": [28, 878, 123456]}
INCEPTION_DETAILS = INCEPTION | {
    "genres": [{"id": 28, "name": "Action"}],
    "overview": "A thief steals secrets from dreams.\n",
    "tagline": "Your mind is the scene of the crime.",
    "homepage": "https://www.warnerbros.com/movies/inception",
    "runtime": 148,
    "credits": {
        "cast": [{"name": f"Actor {n}"} for n in range(30)],
        "crew": [
            {"name": "Emma Thomas", "job": "Producer"},
            {"name": "Christopher Nolan", "job": "Director"},
        ],
    },
}


def results(*movies: dict[str, Any], pages: int = 1, total: int = 1) -> dict[str, Any]:
    return {"results": list(movies), "total_pages": pages, "total_results": total}


@pytest.fixture
def tmdb(client: TestClient, db_session: Session) -> Iterator[FakeService]:
    """A fake TMDB, plus a logged-in user. `client` clears the overrides afterwards."""
    create_user(db_session, "alice", "alice@example.com", is_admin=False)
    user = db_session.scalars(select(User)).one()
    user.must_change_password = False
    db_session.commit()
    fake = FakeService()
    tmdb_client = TmdbClient(API_KEY, transport=httpx.MockTransport(fake.handle))
    app.dependency_overrides[get_tmdb_client] = lambda: tmdb_client
    app.dependency_overrides[get_current_user] = lambda: user
    yield fake


def review(**changes: Any) -> dict[str, Any]:
    return {
        "would_recommend": True,
        "first_watch": True,
        "watch_reason": " The trailer. ",
        "scores": {key: {"score": 8.5, "text": f"About {key}"} for key in CATEGORIES},
    } | changes


@pytest.mark.parametrize("path", ["", "/filters", "/1", "/1/reviews"])
def test_requires_login(client: TestClient, path: str) -> None:
    assert client.get(f"/api/v1/movies{path}").status_code == 401


def test_saving_and_deleting_require_login(client: TestClient) -> None:
    assert client.put(REVIEW_URL, json=review()).status_code == 401
    assert client.delete(REVIEW_URL).status_code == 401


def test_search_translates_results(client: TestClient, tmdb: FakeService) -> None:
    tmdb.returns(results(INCEPTION_RESULT, pages=3, total=41))
    response = client.get("/api/v1/movies", params={"query": " inception "})
    assert response.json() == {
        "items": [
            {
                "id": 27205,
                "title": "Inception",
                "released": "2010-07-15",
                "image_url": "https://image.tmdb.org/t/p/w780/backdrop.jpg",
                "genres": ["Action", "Science Fiction"],  # the unknown genre is left out
                "tmdb_rating": 8.373,
                "tmdb_rating_count": 41038,
            }
        ],
        "total": 41,
        "page": 1,
        "page_count": 3,
        "has_next": True,
    }
    assert tmdb.path == "/3/search/movie"
    assert tmdb.params == {
        "query": "inception",
        "page": "1",
        "include_adult": "false",
        "api_key": API_KEY,
    }


def test_browse_passes_on_filters(client: TestClient, tmdb: FakeService) -> None:
    tmdb.returns(results())
    client.get(
        "/api/v1/movies",
        params={
            "genre": 18,
            "year_from": 1990,
            "year_to": 1999,
            "min_rating": 8,
            "sort": "title",
            "page": 2,
        },
    )
    assert tmdb.path == "/3/discover/movie"
    expected = {
        "with_genres": "18",
        "primary_release_date.gte": "1990-01-01",
        "primary_release_date.lte": "1999-12-31",
        "vote_average.gte": "8",
        "vote_count.gte": "300",
        "sort_by": "title.asc",
        "page": "2",
    }
    assert expected.items() <= tmdb.params.items()


def test_browse_defaults_to_most_popular(client: TestClient, tmdb: FakeService) -> None:
    tmdb.returns(results())
    client.get("/api/v1/movies")
    assert tmdb.params["sort_by"] == "popularity.desc"
    assert "vote_count.gte" not in tmdb.params


def test_newest_leaves_out_unreleased_movies(client: TestClient, tmdb: FakeService) -> None:
    tmdb.returns(results())
    client.get("/api/v1/movies", params={"sort": "newest"})
    assert tmdb.params["primary_release_date.lte"] == datetime.now(UTC).date().isoformat()


def test_never_offers_pages_that_tmdb_refuses(client: TestClient, tmdb: FakeService) -> None:
    tmdb.returns(results(INCEPTION_RESULT, pages=1001, total=20001))
    last = client.get("/api/v1/movies", params={"page": 500}).json()
    assert (last["page_count"], last["has_next"]) == (500, False)
    assert client.get("/api/v1/movies", params={"page": 501}).status_code == 422


def test_rejects_bad_input(client: TestClient, tmdb: FakeService) -> None:
    both = client.get("/api/v1/movies", params={"query": "alien", "genre": 27})
    assert (both.status_code, both.json()["detail"]["code"]) == (400, "filters_with_query")
    backwards = client.get("/api/v1/movies", params={"year_from": 2020, "year_to": 2010})
    assert backwards.json()["detail"]["code"] == "invalid_year_range"
    assert tmdb.request is None


def test_details(client: TestClient, tmdb: FakeService) -> None:
    tmdb.returns(INCEPTION_DETAILS)
    movie = client.get("/api/v1/movies/27205").json()
    assert (tmdb.path, tmdb.params["append_to_response"]) == ("/3/movie/27205", "credits")
    assert movie["directors"] == ["Christopher Nolan"]
    assert movie["cast"] == [f"Actor {n}" for n in range(10)]
    assert movie["genres"] == ["Action"]
    assert movie["runtime_minutes"] == 148
    assert movie["description"] == "A thief steals secrets from dreams."
    assert movie["original_title"] is None  # same as the title, so not worth showing
    assert movie["tmdb_url"] == "https://www.themoviedb.org/movie/27205"


def test_details_handles_sparse_movies(client: TestClient, tmdb: FakeService) -> None:
    sparse = {"id": 1, "title": "X", "release_date": "", "homepage": "javascript:alert(1)"}
    tmdb.returns(sparse | {"runtime": 0, "vote_average": 0, "poster_path": "/p.jpg"})
    movie = client.get("/api/v1/movies/1").json()
    assert movie["released"] is movie["runtime_minutes"] is movie["tmdb_rating"] is None
    assert movie["website"] is None
    assert movie["directors"] == movie["cast"] == movie["genres"] == []
    assert movie["image_url"] == "https://image.tmdb.org/t/p/w780/p.jpg"  # no backdrop


def test_tmdb_problems(
    client: TestClient, tmdb: FakeService, caplog: pytest.LogCaptureFixture
) -> None:
    tmdb.returns({}, status=404)
    missing = client.get("/api/v1/movies/999")
    assert (missing.status_code, missing.json()["detail"]["code"]) == (404, "movie_not_found")
    tmdb.returns({}, status=401)
    down = client.get("/api/v1/movies/1")
    assert down.status_code == 502
    assert down.json()["detail"]["code"] == "movie_database_unavailable"
    assert "TMDB" in caplog.text
    assert API_KEY not in down.text + caplog.text


def test_filters(client: TestClient, tmdb: FakeService) -> None:
    assert {"id": 27, "name": "Horror"} in client.get("/api/v1/movies/filters").json()["genres"]


def test_write_edit_and_delete_review(
    client: TestClient, tmdb: FakeService, db_session: Session
) -> None:
    tmdb.returns(INCEPTION_DETAILS)
    response = client.put(REVIEW_URL, json=review())
    assert response.status_code == 200
    saved = response.json()
    assert (saved["first_watch"], saved["watch_reason"]) == (True, "The trailer.")
    assert saved["hours_played"] is None

    tmdb.returns({}, status=500)  # editing must not depend on TMDB
    edited = client.put(REVIEW_URL, json=review(first_watch=False, watch_reason="")).json()
    assert edited["id"] == saved["id"]
    db_session.expire_all()  # make sure we read back what the database really holds
    listed = client.get("/api/v1/movies/27205/reviews").json()
    assert [category["key"] for category in listed["categories"]] == CATEGORIES
    assert listed["average_score"] == 8.5
    assert listed["reviews"] == [edited]
    assert (edited["first_watch"], edited["watch_reason"]) == (False, "")

    assert client.delete(REVIEW_URL).status_code == 204
    assert client.get("/api/v1/movies/27205/reviews").json()["reviews"] == []


def test_game_with_the_same_id_is_separate(
    client: TestClient, tmdb: FakeService, db_session: Session
) -> None:
    tmdb.returns(INCEPTION_DETAILS)
    client.put(REVIEW_URL, json=review())
    assert client.get("/api/v1/games/27205/reviews").json()["reviews"] == []
    client.delete("/api/v1/games/27205/review")
    [mine] = client.get("/api/v1/my-reviews").json()
    assert (mine["media_type"], mine["media_id"]) == ("movie", "27205")
    assert (mine["title"], mine["first_watch"]) == ("Inception", True)
    item = db_session.scalars(select(MediaItem)).one()
    assert item.image_url == "https://image.tmdb.org/t/p/w1280/backdrop.jpg"


def test_review_needs_movie_fields(client: TestClient, tmdb: FakeService) -> None:
    no_first_watch = review()
    del no_first_watch["first_watch"]
    assert client.put(REVIEW_URL, json=no_first_watch).status_code == 422
    assert client.put(REVIEW_URL, json=review(watch_reason="x" * 5001)).status_code == 422
    game_scores = {"gameplay": {"score": 5}, "overall": {"score": 5}}
    wrong = client.put(REVIEW_URL, json=review(scores=game_scores))
    assert (wrong.status_code, wrong.json()["detail"]["code"]) == (400, "wrong_categories")
