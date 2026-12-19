"""Game search and details, supplied by RAWG."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import get_ready_user
from app.api.errors import check_year_range, media_not_found, page_not_found, provider_errors
from app.media import MediaType
from app.providers.rawg import FILTERS, RawgClient, get_rawg_client
from app.schemas.games import GameDetails, GameFilters, GameSearch, GameSort, GameSummary
from app.schemas.search import SearchResponse

# The login check is on the router, so it can't be forgotten on a new endpoint.
router = APIRouter(prefix="/api/v1/games", tags=["games"], dependencies=[Depends(get_ready_user)])

Rawg = Annotated[RawgClient, Depends(get_rawg_client)]
GameId = Annotated[int, Path(ge=1)]
Year = Annotated[int | None, Query(ge=1950, le=2100)]


def load_game(rawg: RawgClient, game_id: int) -> GameDetails:
    """Fetch a game from RAWG, turning any failure into an HTTP error."""
    with provider_errors(MediaType.GAME, not_found=media_not_found(MediaType.GAME)):
        return rawg.get_details(game_id)


@router.get("", response_model=SearchResponse[GameSummary])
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
) -> SearchResponse[GameSummary]:
    check_year_range(year_from, year_to)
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
    with provider_errors(MediaType.GAME, not_found=page_not_found()):
        return rawg.search(search)


@router.get("/filters", response_model=GameFilters)
def game_filters() -> GameFilters:
    """The platforms and genres that a search can be narrowed to."""
    return FILTERS


@router.get("/{game_id}", response_model=GameDetails)
def game_details(game_id: GameId, rawg: Rawg) -> GameDetails:
    return load_game(rawg, game_id)
