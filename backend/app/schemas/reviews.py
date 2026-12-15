from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.media import MediaType


class CategoryScore(BaseModel):
    score: float = Field(ge=0, le=10, multiple_of=0.5, allow_inf_nan=False)
    text: str = Field(default="", max_length=5000)

    @field_validator("text")
    @classmethod
    def tidy(cls, value: str) -> str:
        return value.replace("\x00", "").strip()  # Postgres text can't hold null characters


class ReviewRequest(BaseModel):
    would_recommend: bool
    hours_played: float | None = Field(default=None, ge=0, le=100_000, allow_inf_nan=False)
    scores: dict[str, CategoryScore]  # by category key; must cover every category


class ReviewResponse(BaseModel):
    id: int
    user_id: int
    username: str
    would_recommend: bool
    hours_played: float | None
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
    updated_at: datetime


class CategoryResponse(BaseModel):
    key: str
    label: str


class ReviewListResponse(BaseModel):
    categories: list[CategoryResponse]  # in display order, so the frontend can build its form
    average_score: float | None  # mean "overall" score, 0-10
    reviews: list[ReviewResponse]  # most recently updated first
