from enum import StrEnum

from pydantic import BaseModel

from app.schemas.search import FilterOption


class MovieSort(StrEnum):
    POPULARITY = "popularity"
    RATING = "rating"
    NEWEST = "newest"
    TITLE = "title"


class MovieFilters(BaseModel):
    """How to narrow down or order the list when browsing. Everything is optional."""

    genre: int | None = None
    year_from: int | None = None
    year_to: int | None = None
    min_rating: int | None = None
    sort: MovieSort | None = None  # None means most popular first


class MovieSummary(BaseModel):
    """A movie as shown in a list of search results."""

    id: int  # TMDB's ID
    title: str
    released: str | None  # ISO date
    image_url: str | None
    genres: list[str]
    tmdb_rating: float | None  # TMDB users' average, 0-10
    tmdb_rating_count: int


class MovieDetails(MovieSummary):
    original_title: str | None  # only when it differs from `title`
    tagline: str
    description: str
    website: str | None
    directors: list[str]
    cast: list[str]  # the main actors only, most prominent first
    runtime_minutes: int | None
    tmdb_url: str


class MovieFilterOptions(BaseModel):
    genres: list[FilterOption]
