from datetime import datetime

from pydantic import BaseModel, Field, field_validator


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


class CategoryResponse(BaseModel):
    key: str
    label: str


class ReviewListResponse(BaseModel):
    categories: list[CategoryResponse]  # in display order, so the frontend can build its form
    average_score: float | None  # mean "overall" score, 0-10
    reviews: list[ReviewResponse]  # most recently updated first
