"""Review endpoints. The logic lives in app/reviews.py, ready to share with other media."""

from dataclasses import asdict
from statistics import fmean

from fastapi import APIRouter, Depends, status

from app import reviews
from app.api.deps import DbSession, ReadyUser, get_ready_user
from app.api.errors import api_error
from app.api.games import GameId, Rawg, load_game
from app.media import CATEGORIES, OVERALL, MediaType
from app.models import Review
from app.schemas.reviews import (
    CategoryResponse,
    CategoryScore,
    MyReviewResponse,
    ReviewListResponse,
    ReviewRequest,
    ReviewResponse,
)

router = APIRouter(
    prefix="/api/v1/games/{game_id}", tags=["reviews"], dependencies=[Depends(get_ready_user)]
)

# Not under /games, because your reviews can be of any type of media.
my_reviews_router = APIRouter(prefix="/api/v1/my-reviews", tags=["reviews"])


def _to_response(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        user_id=review.user_id,
        username=review.user.username,
        would_recommend=review.would_recommend,
        hours_played=review.hours_played,
        scores={
            key: CategoryScore(score=entry.score, text=entry.text)
            for key, entry in review.scores.items()
        },
        created_at=review.created_at,
        updated_at=review.updated_at,
    )


@router.get("/reviews", response_model=ReviewListResponse)
def list_game_reviews(game_id: GameId, db: DbSession) -> ReviewListResponse:
    found = reviews.list_reviews(db, MediaType.GAME, str(game_id))
    overall = [review.scores[OVERALL.key].score for review in found]
    return ReviewListResponse(
        categories=[CategoryResponse(**asdict(c)) for c in CATEGORIES[MediaType.GAME]],
        average_score=round(fmean(overall), 1) if overall else None,
        reviews=[_to_response(review) for review in found],
    )


# "review", not "reviews": each user has at most one per game, so it needs no ID of its own.
# PUT means "make it look like this", which covers both writing and editing.
@router.put("/review", response_model=ReviewResponse)
def save_my_review(
    game_id: GameId, body: ReviewRequest, user: ReadyUser, db: DbSession, rawg: Rawg
) -> ReviewResponse:
    def fetch_info() -> reviews.MediaInfo:
        game = load_game(rawg, game_id)
        return reviews.MediaInfo(title=game.name, image_url=game.image_url)

    try:
        review = reviews.save_review(db, user, MediaType.GAME, str(game_id), body, fetch_info)
    except reviews.WrongCategoriesError:
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "wrong_categories",
            "Please give a score for every category.",
        ) from None
    return _to_response(review)


@router.delete("/review", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_review(game_id: GameId, user: ReadyUser, db: DbSession) -> None:
    reviews.delete_review(db, user, MediaType.GAME, str(game_id))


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
            updated_at=review.updated_at,
        )
        for review in reviews.list_user_reviews(db, user)
    ]
