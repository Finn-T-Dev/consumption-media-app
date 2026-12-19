"""Movie search and details, supplied by TMDB."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.deps import get_ready_user
from app.api.errors import (
    api_error,
    check_year_range,
    media_not_found,
    page_not_found,
    provider_errors,
)
from app.media import MediaType
from app.providers.tmdb import FILTER_OPTIONS, MAX_PAGE, TmdbClient, get_tmdb_client
from app.schemas.movies import (
    MovieDetails,
    MovieFilterOptions,
    MovieFilters,
    MovieSort,
    MovieSummary,
)
from app.schemas.search import SearchResponse

router = APIRouter(prefix="/api/v1/movies", tags=["movies"], dependencies=[Depends(get_ready_user)])

Tmdb = Annotated[TmdbClient, Depends(get_tmdb_client)]
MovieId = Annotated[int, Path(ge=1)]
Year = Annotated[int | None, Query(ge=1870, le=2100)]


def load_movie(tmdb: TmdbClient, movie_id: int) -> MovieDetails:
    """Fetch a movie from TMDB, turning any failure into an HTTP error."""
    with provider_errors(MediaType.MOVIE, not_found=media_not_found(MediaType.MOVIE)):
        return tmdb.get_details(movie_id)


@router.get("", response_model=SearchResponse[MovieSummary])
def search_movies(
    tmdb: Tmdb,
    query: Annotated[str, Query(max_length=100)] = "",
    genre: int | None = None,
    year_from: Year = None,
    year_to: Year = None,
    min_rating: Annotated[int | None, Query(ge=0, le=10)] = None,
    sort: MovieSort | None = None,
    page: Annotated[int, Query(ge=1, le=MAX_PAGE)] = 1,
) -> SearchResponse[MovieSummary]:
    """Search by title, or browse with filters. TMDB can't do both at once."""
    query = query.strip()
    filters = MovieFilters(
        genre=genre, year_from=year_from, year_to=year_to, min_rating=min_rating, sort=sort
    )
    if query and filters != MovieFilters():
        # Better to say so than to quietly ignore the filters.
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "filters_with_query",
            "Movies can be searched by title or filtered, but not both at once.",
        )
    check_year_range(year_from, year_to)
    with provider_errors(MediaType.MOVIE, not_found=page_not_found()):
        return tmdb.search(query, page) if query else tmdb.browse(filters, page)


@router.get("/filters", response_model=MovieFilterOptions)
def movie_filters() -> MovieFilterOptions:
    """The genres that the list can be narrowed to."""
    return FILTER_OPTIONS


@router.get("/{movie_id}", response_model=MovieDetails)
def movie_details(movie_id: MovieId, tmdb: Tmdb) -> MovieDetails:
    return load_movie(tmdb, movie_id)
