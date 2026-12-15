from enum import StrEnum

from pydantic import BaseModel


class GameSort(StrEnum):
    RELEVANCE = "relevance"
    POPULARITY = "popularity"
    METACRITIC = "metacritic"
    NEWEST = "newest"
    NAME = "name"


class GameSearch(BaseModel):
    """What to search for. Everything is optional: no filters means "browse all games"."""

    query: str = ""
    platform: int | None = None
    genre: int | None = None
    year_from: int | None = None
    year_to: int | None = None
    min_metacritic: int | None = None
    sort: GameSort = GameSort.RELEVANCE
    page: int = 1


class GameSummary(BaseModel):
    """A game as shown in a list of search results."""

    id: int  # RAWG's ID
    name: str
    released: str | None  # ISO date
    image_url: str | None
    platforms: list[str]
    genres: list[str]
    metacritic: int | None  # 0-100


class GameSearchResponse(BaseModel):
    items: list[GameSummary]
    total: int
    page: int
    page_size: int
    has_next: bool


class GameDetails(GameSummary):
    original_name: str | None  # only when it differs from `name`
    description: str
    website: str | None
    developers: list[str]
    publishers: list[str]
    rawg_rating: float | None  # RAWG users' average, 0-5
    rawg_rating_count: int
    rawg_url: str


class FilterOption(BaseModel):
    id: int
    name: str


class GameFilters(BaseModel):
    platforms: list[FilterOption]
    genres: list[FilterOption]
