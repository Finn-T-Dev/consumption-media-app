from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, attribute_keyed_dict, mapped_column, relationship

from app.db import Base
from app.models.media_item import MediaItem
from app.models.user import User


class Review(Base):
    """One user's review of one media item. They can edit it, but not write a second."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("user_id", "media_item_id"),
        CheckConstraint("hours_played >= 0", name="hours_played_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    media_item_id: Mapped[int] = mapped_column(ForeignKey("media_items.id"), index=True)
    would_recommend: Mapped[bool]
    # Only some media types use these; they stay null for the others.
    hours_played: Mapped[float | None] = mapped_column(Numeric(7, 1, asdecimal=False))  # games
    first_watch: Mapped[bool | None]  # movies: was this their first time seeing it?
    watch_reason: Mapped[str | None] = mapped_column(Text)  # movies: what drew them to it
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship()
    media_item: Mapped[MediaItem] = relationship()
    # Used like a dictionary: review.scores["gameplay"].score
    scores: Mapped[dict[str, "ReviewScore"]] = relationship(
        collection_class=attribute_keyed_dict("category"),
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ReviewScore(Base):
    """The score and text for one category of a review."""

    __tablename__ = "review_scores"
    __table_args__ = (
        CheckConstraint("score BETWEEN 0 AND 10 AND score * 2 = floor(score * 2)", name="score"),
    )

    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    category: Mapped[str] = mapped_column(String(30), primary_key=True)  # a key from app.media
    score: Mapped[float] = mapped_column(Numeric(3, 1, asdecimal=False))
    text: Mapped[str] = mapped_column(Text, default="", server_default="")
