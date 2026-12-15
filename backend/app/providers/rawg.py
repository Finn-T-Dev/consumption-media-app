"""Client for the RAWG video game database (https://api.rawg.io/docs/)."""

import logging
from datetime import UTC, datetime
from functools import lru_cache

import httpx
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.providers import ProviderError, ProviderNotFoundError
from app.schemas.games import (
    FilterOption,
    GameDetails,
    GameFilters,
    GameSearch,
    GameSearchResponse,
    GameSort,
    GameSummary,
)

logger = logging.getLogger(__name__)

BASE_URL = "https://api.rawg.io/api"
PAGE_SIZE = 20
EARLIEST_DATE = "1950-01-01"
LATEST_DATE = "2100-12-31"

_ORDERING = {
    GameSort.POPULARITY: "-added",
    GameSort.METACRITIC: "-metacritic",
    GameSort.NEWEST: "-released",
    GameSort.NAME: "name",
}

# RAWG's own IDs. These almost never change, so keeping a copy saves API calls.
FILTERS = GameFilters(
    platforms=[
        FilterOption(id=1, name="PC"),
        FilterOption(id=2, name="PlayStation"),
        FilterOption(id=3, name="Xbox"),
        FilterOption(id=7, name="Nintendo"),
        FilterOption(id=5, name="Apple Macintosh"),
        FilterOption(id=6, name="Linux"),
        FilterOption(id=4, name="iOS"),
        FilterOption(id=8, name="Android"),
        FilterOption(id=11, name="SEGA"),
        FilterOption(id=9, name="Atari"),
        FilterOption(id=10, name="Commodore / Amiga"),
        FilterOption(id=12, name="3DO"),
        FilterOption(id=13, name="Neo Geo"),
        FilterOption(id=14, name="Web"),
    ],
    genres=[
        FilterOption(id=4, name="Action"),
        FilterOption(id=3, name="Adventure"),
        FilterOption(id=11, name="Arcade"),
        FilterOption(id=28, name="Board Games"),
        FilterOption(id=17, name="Card"),
        FilterOption(id=40, name="Casual"),
        FilterOption(id=34, name="Educational"),
        FilterOption(id=19, name="Family"),
        FilterOption(id=6, name="Fighting"),
        FilterOption(id=51, name="Indie"),
        FilterOption(id=59, name="Massively Multiplayer"),
        FilterOption(id=83, name="Platformer"),
        FilterOption(id=7, name="Puzzle"),
        FilterOption(id=1, name="Racing"),
        FilterOption(id=5, name="RPG"),
        FilterOption(id=2, name="Shooter"),
        FilterOption(id=14, name="Simulation"),
        FilterOption(id=15, name="Sports"),
        FilterOption(id=10, name="Strategy"),
    ],
)


# The parts of RAWG's replies that we use. RAWG is community-edited and often leaves
# fields out or null, so almost everything has a default.
class _Named(BaseModel):
    name: str


class _PlatformEntry(BaseModel):
    platform: _Named


class _RawgGame(BaseModel):
    id: int
    slug: str
    name: str
    released: str | None = None
    background_image: str | None = None
    metacritic: int | None = None
    platforms: list[_PlatformEntry] | None = None
    parent_platforms: list[_PlatformEntry] | None = None
    genres: list[_Named] | None = None


class _RawgGameDetails(_RawgGame):
    name_original: str | None = None
    description_raw: str | None = None
    website: str | None = None
    developers: list[_Named] | None = None
    publishers: list[_Named] | None = None
    rating: float | None = None
    ratings_count: int | None = None


class _RawgSearchPage(BaseModel):
    count: int
    next: str | None = None
    results: list[_RawgGame]


class RawgClient:
    def __init__(self, api_key: str, transport: httpx.BaseTransport | None = None) -> None:
        """`transport` lets tests supply canned replies instead of using the network."""
        self._api_key = api_key
        self._http = httpx.Client(base_url=BASE_URL, timeout=10, transport=transport)

    def search(self, search: GameSearch) -> GameSearchResponse:
        result = self._get("/games", _search_params(search), _RawgSearchPage)
        return GameSearchResponse(
            items=[_to_summary(game) for game in result.results],
            total=result.count,
            page=search.page,
            page_size=PAGE_SIZE,
            has_next=result.next is not None,
        )

    def get_details(self, game_id: int) -> GameDetails:
        return _to_details(self._get(f"/games/{game_id}", {}, _RawgGameDetails))

    def _get[T: BaseModel](self, path: str, params: dict[str, str], model: type[T]) -> T:
        # The API key is part of the URL, so never log the URL or an httpx error's text.
        try:
            response = self._http.get(path, params={**params, "key": self._api_key})
        except httpx.HTTPError as exc:
            logger.warning("RAWG request to %s failed: %s", path, type(exc).__name__)
            raise ProviderError("RAWG could not be reached") from None
        if response.status_code == httpx.codes.NOT_FOUND:
            raise ProviderNotFoundError
        if response.status_code != httpx.codes.OK:
            # 401 means a bad API key or that the monthly request limit has been used up.
            logger.warning("RAWG request to %s returned %s", path, response.status_code)
            raise ProviderError(f"RAWG returned {response.status_code}")
        try:
            return model.model_validate_json(response.content)
        except ValidationError as exc:
            fields = [error["loc"] for error in exc.errors()]
            logger.warning("RAWG reply from %s had unexpected fields: %s", path, fields)
            raise ProviderError("RAWG sent an unexpected reply") from None


@lru_cache
def get_rawg_client() -> RawgClient:
    """FastAPI dependency. One shared client, so connections to RAWG are reused."""
    return RawgClient(get_settings().rawg_api_key)


def _search_params(search: GameSearch) -> dict[str, str]:
    params = {"page": str(search.page), "page_size": str(PAGE_SIZE)}
    if search.query:
        params["search"] = search.query
    if search.platform is not None:
        params["parent_platforms"] = str(search.platform)
    if search.genre is not None:
        params["genres"] = str(search.genre)
    if search.min_metacritic is not None:
        params["metacritic"] = f"{search.min_metacritic},100"

    start = f"{search.year_from}-01-01" if search.year_from else EARLIEST_DATE
    end = f"{search.year_to}-12-31" if search.year_to else LATEST_DATE
    if search.sort is GameSort.NEWEST and search.year_to is None:
        # RAWG lists made-up future dates, which would otherwise fill the first pages.
        end = datetime.now(UTC).date().isoformat()
    if search.year_from or search.year_to or search.sort is GameSort.NEWEST:
        params["dates"] = f"{start},{end}"

    if search.sort in _ORDERING:
        params["ordering"] = _ORDERING[search.sort]
        if search.query:
            # By default RAWG matches games containing *any* of the words. Relevance puts
            # the weak matches last, but any other order would mix them in.
            params["search_exact"] = "true"
    return params


def _to_summary(game: _RawgGame) -> GameSummary:
    return GameSummary(
        id=game.id,
        name=game.name,
        released=game.released,
        image_url=_resized(game.background_image, 640),
        platforms=_platform_names(game.parent_platforms),  # "PlayStation", not "PS4", "PS5"...
        genres=_names(game.genres),
        metacritic=game.metacritic,
    )


def _to_details(game: _RawgGameDetails) -> GameDetails:
    return GameDetails(
        id=game.id,
        name=game.name,
        original_name=game.name_original if game.name_original != game.name else None,
        released=game.released,
        description=(game.description_raw or "").strip(),
        image_url=_resized(game.background_image, 1280),
        website=_safe_url(game.website),
        platforms=_platform_names(game.platforms),
        genres=_names(game.genres),
        developers=_names(game.developers),
        publishers=_names(game.publishers),
        metacritic=game.metacritic,
        rawg_rating=game.rating if game.ratings_count and game.rating else None,
        rawg_rating_count=game.ratings_count or 0,
        rawg_url=f"https://rawg.io/games/{game.slug}",
    )


def _names(entries: list[_Named] | None) -> list[str]:
    return [entry.name for entry in entries or []]


def _platform_names(entries: list[_PlatformEntry] | None) -> list[str]:
    return [entry.platform.name for entry in entries or []]


def _resized(url: str | None, width: int) -> str | None:
    """RAWG originals can be several hundred KB each; its image server can shrink them."""
    if not url:
        return None
    for folder in ("games", "screenshots"):
        url = url.replace(
            f"https://media.rawg.io/media/{folder}/",
            f"https://media.rawg.io/media/resize/{width}/-/{folder}/",
        )
    return url


def _safe_url(url: str | None) -> str | None:
    """Anyone can edit RAWG, so don't pass on links such as "javascript:..."."""
    return url if url and url.lower().startswith(("https://", "http://")) else None
