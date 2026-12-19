from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.media import MediaType


def _tidy(value: str) -> str:
    return value.replace("\x00", "").strip()  # Postgres text can't hold null characters


def _round_hours(hours: float | None) -> float | None:
    return None if hours is None else round(hours, 1)


Comment = Annotated[str, Field(max_length=5000), AfterValidator(_tidy)]


class CategoryScore(BaseModel):
    score: float = Field(ge=0, le=10, multiple_of=0.5, allow_inf_nan=False)
    text: Comment = ""


class ReviewRequest(BaseModel):
    """What every review has. Each media type adds its own fields in a subclass.

    An added field must have the same name as its column in app/models/review.py.
    """

    would_recommend: bool
    scores: dict[str, CategoryScore]  # by category key; must cover every category

    def extra_fields(self) -> dict[str, object]:
        """The fields that a subclass added, ready to copy onto a Review."""
        return self.model_dump(exclude=set(ReviewRequest.model_fields))


class GameReviewRequest(ReviewRequest):
    hours_played: Annotated[
        float | None, Field(ge=0, le=100_000, allow_inf_nan=False), AfterValidator(_round_hours)
    ] = None


class MovieReviewRequest(ReviewRequest):
    first_watch: bool
    watch_reason: Comment = ""


class ReviewResponse(BaseModel):
    id: int
    user_id: int
    username: str
    would_recommend: bool
    hours_played: float | None  # null unless it's a game
    first_watch: bool | None  # null unless it's a movie
    watch_reason: str | None  # null unless it's a movie
    scores: dict[str, CategoryScore]
    created_at: datetime
    updated_at: datetime


class MyReviewResponse(BaseModel):
    """One line in the list of your own reviews: the verdict, and what it's about."""

    media_type: MediaType
    media_id: str  # the provider's ID, as used in page addresses
    title: str
    image_url: str | None
    overall_score: float
    would_recommend: bool
    hours_played: float | None
    first_watch: bool | None
    updated_at: datetime


class CategoryResponse(BaseModel):
    key: str
    label: str


class ReviewListResponse(BaseModel):
    categories: list[CategoryResponse]  # in display order, so the frontend can build its form
    average_score: float | None  # mean "overall" score, 0-10
    reviews: list[ReviewResponse]  # most recently updated first
