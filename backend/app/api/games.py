"""Game search and details, supplied by RAWG."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.api.deps import get_ready_user
from app.api.errors import api_error
from app.providers import ProviderError, ProviderNotFoundError
from app.providers.rawg import FILTERS, RawgClient, get_rawg_client
from app.schemas.games import (
    GameDetails,
    GameFilters,
    GameSearch,
    GameSearchResponse,
    GameSort,
)

# The login check is on the router, so it can't be forgotten on a new endpoint.
router = APIRouter(prefix="/api/v1/games", tags=["games"], dependencies=[Depends(get_ready_user)])

Rawg = Annotated[RawgClient, Depends(get_rawg_client)]
GameId = Annotated[int, Path(ge=1)]
Year = Annotated[int | None, Query(ge=1950, le=2100)]


def _provider_down() -> HTTPException:
    return api_error(
        status.HTTP_502_BAD_GATEWAY,
        "game_database_unavailable",
        "The game database isn't responding. Please try again later.",
    )


def load_game(rawg: RawgClient, game_id: int) -> GameDetails:
    """Fetch a game from RAWG, turning any failure into an HTTP error."""
    try:
        return rawg.get_details(game_id)
    except ProviderNotFoundError:
        raise api_error(
            status.HTTP_404_NOT_FOUND, "game_not_found", "We couldn't find that game."
        ) from None
    except ProviderError:
        raise _provider_down() from None


@router.get("", response_model=GameSearchResponse)
def search_games(
    rawg: Rawg,
    query: Annotated[str, Query(max_length=100)] = "",
    platform: int | None = None,
    genre: int | None = None,
    year_from: Year = None,
    year_to: Year = None,
    min_metacritic: Annotated[int | None, Query(ge=0, le=100)] = None,
    sort: GameSort = GameSort.RELEVANCE,
    page: Annotated[int, Query(ge=1)] = 1,
) -> GameSearchResponse:
    if year_from and year_to and year_from > year_to:
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "invalid_year_range",
            'The "from" year must not be after the "to" year.',
        )
    search = GameSearch(
        query=query.strip(),
        platform=platform,
        genre=genre,
        year_from=year_from,
        year_to=year_to,
        min_metacritic=min_metacritic,
        sort=sort,
        page=page,
    )
    try:
        return rawg.search(search)
    except ProviderNotFoundError:
        raise api_error(
            status.HTTP_404_NOT_FOUND, "page_not_found", "There are no results on this page."
        ) from None
    except ProviderError:
        raise _provider_down() from None


@router.get("/filters", response_model=GameFilters)
def game_filters() -> GameFilters:
    """The platforms and genres that a search can be narrowed to."""
    return FILTERS


@router.get("/{game_id}", response_model=GameDetails)
def game_details(game_id: GameId, rawg: Rawg) -> GameDetails:
    return load_game(rawg, game_id)
