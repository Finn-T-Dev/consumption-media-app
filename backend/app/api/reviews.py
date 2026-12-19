"""Review endpoints for every media type. The logic they share lives in app/reviews.py."""

from collections.abc import Callable
from dataclasses import asdict
from statistics import fmean

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import reviews
from app.api.deps import DbSession, ReadyUser, get_ready_user
from app.api.errors import api_error
from app.api.games import GameId, Rawg, load_game
from app.api.movies import MovieId, Tmdb, load_movie
from app.media import CATEGORIES, OVERALL, MediaType
from app.models import Review, User
from app.schemas.reviews import (
    CategoryResponse,
    CategoryScore,
    GameReviewRequest,
    MovieReviewRequest,
    MyReviewResponse,
    ReviewListResponse,
    ReviewRequest,
    ReviewResponse,
)

games_router = APIRouter(
    prefix="/api/v1/games/{game_id}", tags=["reviews"], dependencies=[Depends(get_ready_user)]
)
movies_router = APIRouter(
    prefix="/api/v1/movies/{movie_id}", tags=["reviews"], dependencies=[Depends(get_ready_user)]
)

# Not under /games or /movies, because your reviews can be of any type of media.
my_reviews_router = APIRouter(prefix="/api/v1/my-reviews", tags=["reviews"])


def _to_response(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        user_id=review.user_id,
        username=review.user.username,
        would_recommend=review.would_recommend,
        hours_played=review.hours_played,
        first_watch=review.first_watch,
        watch_reason=review.watch_reason,
        scores={
            key: CategoryScore(score=entry.score, text=entry.text)
            for key, entry in review.scores.items()
        },
        created_at=review.created_at,
        updated_at=review.updated_at,
    )


def _list(db: Session, media_type: MediaType, external_id: int) -> ReviewListResponse:
    found = reviews.list_reviews(db, media_type, str(external_id))
    overall = [review.scores[OVERALL.key].score for review in found]
    return ReviewListResponse(
        categories=[CategoryResponse(**asdict(c)) for c in CATEGORIES[media_type]],
        average_score=round(fmean(overall), 1) if overall else None,
        reviews=[_to_response(review) for review in found],
    )


def _save(
    db: Session,
    user: User,
    media_type: MediaType,
    external_id: int,
    body: ReviewRequest,
    fetch_info: Callable[[], reviews.MediaInfo],
) -> ReviewResponse:
    try:
        review = reviews.save_review(db, user, media_type, str(external_id), body, fetch_info)
    except reviews.WrongCategoriesError:
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "wrong_categories",
            "Please give a score for every category.",
        ) from None
    return _to_response(review)


# "/review" is yours, "/reviews" is everyone's. Each user has at most one per item, so it needs
# no ID of its own. PUT means "make it look like this", which covers both writing and editing.


@games_router.get("/reviews", response_model=ReviewListResponse)
def list_game_reviews(game_id: GameId, db: DbSession) -> ReviewListResponse:
    return _list(db, MediaType.GAME, game_id)


@games_router.put("/review", response_model=ReviewResponse)
def save_my_game_review(
    game_id: GameId, body: GameReviewRequest, user: ReadyUser, db: DbSession, rawg: Rawg
) -> ReviewResponse:
    def fetch_info() -> reviews.MediaInfo:
        game = load_game(rawg, game_id)
        return reviews.MediaInfo(title=game.name, image_url=game.image_url)

    return _save(db, user, MediaType.GAME, game_id, body, fetch_info)


@games_router.delete("/review", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_game_review(game_id: GameId, user: ReadyUser, db: DbSession) -> None:
    reviews.delete_review(db, user, MediaType.GAME, str(game_id))


@movies_router.get("/reviews", response_model=ReviewListResponse)
def list_movie_reviews(movie_id: MovieId, db: DbSession) -> ReviewListResponse:
    return _list(db, MediaType.MOVIE, movie_id)


@movies_router.put("/review", response_model=ReviewResponse)
def save_my_movie_review(
    movie_id: MovieId, body: MovieReviewRequest, user: ReadyUser, db: DbSession, tmdb: Tmdb
) -> ReviewResponse:
    def fetch_info() -> reviews.MediaInfo:
        movie = load_movie(tmdb, movie_id)
        return reviews.MediaInfo(title=movie.title, image_url=movie.image_url)

    return _save(db, user, MediaType.MOVIE, movie_id, body, fetch_info)


@movies_router.delete("/review", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_movie_review(movie_id: MovieId, user: ReadyUser, db: DbSession) -> None:
    reviews.delete_review(db, user, MediaType.MOVIE, str(movie_id))


@my_reviews_router.get("", response_model=list[MyReviewResponse])
def list_my_reviews(user: ReadyUser, db: DbSession) -> list[MyReviewResponse]:
    return [
        MyReviewResponse(
            media_type=MediaType(review.media_item.media_type),
            media_id=review.media_item.external_id,
            title=review.media_item.title,
            image_url=review.media_item.image_url,
            overall_score=review.scores[OVERALL.key].score,
            would_recommend=review.would_recommend,
            hours_played=review.hours_played,
            first_watch=review.first_watch,
            updated_at=review.updated_at,
        )
        for review in reviews.list_user_reviews(db, user)
    ]
