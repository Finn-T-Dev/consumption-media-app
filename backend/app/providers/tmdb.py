"""Client for The Movie Database (https://developer.themoviedb.org/reference)."""

from datetime import UTC, datetime
from functools import lru_cache

import httpx
from pydantic import BaseModel

from app.config import get_settings
from app.providers.json_api import JsonApi, safe_url
from app.schemas.movies import (
    MovieDetails,
    MovieFilterOptions,
    MovieFilters,
    MovieSort,
    MovieSummary,
)
from app.schemas.search import FilterOption, SearchResponse

BASE_URL = "https://api.themoviedb.org/3"
IMAGE_URL = "https://image.tmdb.org/t/p"
MAX_PAGE = 500  # TMDB refuses to go further, however many pages it says there are
MAX_CAST = 10

_SORT_BY = {
    MovieSort.POPULARITY: "popularity.desc",
    MovieSort.RATING: "vote_average.desc",
    MovieSort.NEWEST: "primary_release_date.desc",
    MovieSort.TITLE: "title.asc",
}

# An average from a few votes means little, so ratings need this many to count.
MIN_VOTES_FOR_RATING = 300
# Otherwise these orders start with pages of entries that almost nobody has heard of.
MIN_VOTES_TO_LIST = 10

# TMDB's own IDs. These almost never change, so keeping a copy saves API calls.
_GENRES = {
    28: "Action",
    12: "Adventure",
    16: "Animation",
    35: "Comedy",
    80: "Crime",
    99: "Documentary",
    18: "Drama",
    10751: "Family",
    14: "Fantasy",
    36: "History",
    27: "Horror",
    10402: "Music",
    9648: "Mystery",
    10749: "Romance",
    878: "Science Fiction",
    10770: "TV Movie",
    53: "Thriller",
    10752: "War",
    37: "Western",
}
FILTER_OPTIONS = MovieFilterOptions(
    genres=[FilterOption(id=genre_id, name=name) for genre_id, name in _GENRES.items()]
)


# The parts of TMDB's replies that we use. Unknown values can be missing, null or "".
class _TmdbMovie(BaseModel):
    id: int
    title: str
    release_date: str | None = None
    poster_path: str | None = None
    backdrop_path: str | None = None
    vote_average: float | None = None
    vote_count: int | None = None


class _TmdbSearchResult(_TmdbMovie):
    genre_ids: list[int] | None = None


class _TmdbSearchPage(BaseModel):
    results: list[_TmdbSearchResult]
    total_pages: int
    total_results: int


class _Named(BaseModel):
    name: str


class _CrewMember(_Named):
    job: str | None = None


class _Credits(BaseModel):
    cast: list[_Named] = []
    crew: list[_CrewMember] = []


class _TmdbMovieDetails(_TmdbMovie):
    original_title: str | None = None
    tagline: str | None = None
    overview: str | None = None
    homepage: str | None = None
    runtime: int | None = None
    genres: list[_Named] | None = None
    credits: _Credits = _Credits()


class TmdbClient:
    def __init__(self, api_key: str, transport: httpx.BaseTransport | None = None) -> None:
        self._api = JsonApi("TMDB", BASE_URL, {"api_key": api_key}, transport)

    def search(self, query: str, page: int) -> SearchResponse[MovieSummary]:
        """Find movies by title, best match first. TMDB can't filter or sort these."""
        return self._get_page("/search/movie", {"query": query}, page)

    def browse(self, filters: MovieFilters, page: int) -> SearchResponse[MovieSummary]:
        """List movies by genre, year and so on. TMDB can't combine this with a text search."""
        return self._get_page("/discover/movie", _browse_params(filters), page)

    def get_details(self, movie_id: int) -> MovieDetails:
        # "append_to_response" includes the cast and crew, which would be a second request.
        params = {"append_to_response": "credits"}
        return _to_details(self._api.get(f"/movie/{movie_id}", params, _TmdbMovieDetails))

    def _get_page(
        self, path: str, params: dict[str, str], page: int
    ) -> SearchResponse[MovieSummary]:
        params = {**params, "page": str(page), "include_adult": "false"}
        result = self._api.get(path, params, _TmdbSearchPage)
        page_count = min(result.total_pages, MAX_PAGE)
        return SearchResponse(
            items=[_to_summary(movie) for movie in result.results],
            total=result.total_results,
            page=page,
            page_count=page_count,
            has_next=page < page_count,
        )


@lru_cache
def get_tmdb_client() -> TmdbClient:
    """FastAPI dependency. One shared client, so connections to TMDB are reused."""
    return TmdbClient(get_settings().tmdb_api_key)


def _browse_params(filters: MovieFilters) -> dict[str, str]:
    sort = filters.sort or MovieSort.POPULARITY
    params = {"sort_by": _SORT_BY[sort]}
    if filters.genre is not None:
        params["with_genres"] = str(filters.genre)
    if filters.year_from is not None:
        params["primary_release_date.gte"] = f"{filters.year_from}-01-01"
    if filters.year_to is not None:
        params["primary_release_date.lte"] = f"{filters.year_to}-12-31"
    elif sort is MovieSort.NEWEST:
        # Otherwise movies announced for years ahead would fill the first pages.
        params["primary_release_date.lte"] = datetime.now(UTC).date().isoformat()

    if filters.min_rating is not None:
        params["vote_average.gte"] = str(filters.min_rating)
    if filters.min_rating is not None or sort is MovieSort.RATING:
        params["vote_count.gte"] = str(MIN_VOTES_FOR_RATING)
    elif sort in (MovieSort.NEWEST, MovieSort.TITLE):
        params["vote_count.gte"] = str(MIN_VOTES_TO_LIST)
    return params


def _to_summary(movie: _TmdbSearchResult) -> MovieSummary:
    return MovieSummary(
        id=movie.id,
        title=movie.title,
        released=movie.release_date or None,
        image_url=_image_url(movie, "w780"),
        genres=[_GENRES[genre_id] for genre_id in movie.genre_ids or [] if genre_id in _GENRES],
        tmdb_rating=_rating(movie),
        tmdb_rating_count=movie.vote_count or 0,
    )


def _to_details(movie: _TmdbMovieDetails) -> MovieDetails:
    return MovieDetails(
        id=movie.id,
        title=movie.title,
        original_title=movie.original_title if movie.original_title != movie.title else None,
        released=movie.release_date or None,
        tagline=(movie.tagline or "").strip(),
        description=(movie.overview or "").strip(),
        image_url=_image_url(movie, "w1280"),
        website=safe_url(movie.homepage),
        genres=[genre.name for genre in movie.genres or []],
        directors=[person.name for person in movie.credits.crew if person.job == "Director"],
        cast=[person.name for person in movie.credits.cast[:MAX_CAST]],
        runtime_minutes=movie.runtime or None,  # TMDB uses 0 for "unknown"
        tmdb_rating=_rating(movie),
        tmdb_rating_count=movie.vote_count or 0,
        tmdb_url=f"https://www.themoviedb.org/movie/{movie.id}",
    )


def _rating(movie: _TmdbMovie) -> float | None:
    return movie.vote_average if movie.vote_count and movie.vote_average else None


def _image_url(movie: _TmdbMovie, backdrop_size: str) -> str | None:
    """Prefer the wide "backdrop" to the tall poster, because our pages show wide images."""
    if movie.backdrop_path:
        return f"{IMAGE_URL}/{backdrop_size}{movie.backdrop_path}"
    if movie.poster_path:
        return f"{IMAGE_URL}/w780{movie.poster_path}"
    return None
