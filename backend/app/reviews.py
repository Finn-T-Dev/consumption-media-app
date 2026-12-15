"""Reading and writing reviews, for any type of media. Knows nothing about HTTP."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload, selectinload

from app.media import CATEGORIES, MediaType
from app.models import MediaItem, Review, ReviewScore, User
from app.schemas.reviews import ReviewRequest


class WrongCategoriesError(Exception):
    """The scores don't match the categories for this type of media."""


@dataclass(frozen=True)
class MediaInfo:
    title: str
    image_url: str | None


def list_reviews(db: Session, media_type: MediaType, external_id: str) -> list[Review]:
    return list(
        db.scalars(
            select(Review)
            .join(MediaItem)
            .where(MediaItem.media_type == media_type, MediaItem.external_id == external_id)
            # Load usernames and scores now, rather than with extra queries per review.
            .options(joinedload(Review.user), selectinload(Review.scores))
            .order_by(Review.updated_at.desc(), Review.id.desc())
        )
    )


def list_user_reviews(db: Session, user: User) -> list[Review]:
    """Everything the user has reviewed, of every media type."""
    return list(
        db.scalars(
            select(Review)
            .where(Review.user_id == user.id)
            .options(joinedload(Review.media_item), selectinload(Review.scores))
            .order_by(Review.updated_at.desc(), Review.id.desc())
        )
    )


def save_review(
    db: Session,
    user: User,
    media_type: MediaType,
    external_id: str,
    data: ReviewRequest,
    fetch_info: Callable[[], MediaInfo],
) -> Review:
    """Create the user's review of this item, or replace the one they already wrote.

    `fetch_info` asks the provider about the item. It's only called for an item's very
    first review, so later ones don't depend on the provider being up.
    """
    if data.scores.keys() != {category.key for category in CATEGORIES[media_type]}:
        raise WrongCategoriesError

    item = _find_item_locked(db, media_type, external_id)
    if item is None:
        info = fetch_info()
        # "Do nothing" covers two people writing the first review at the same moment.
        db.execute(
            insert(MediaItem)
            .values(
                media_type=media_type,
                external_id=external_id,
                title=info.title[:500],
                image_url=info.image_url,
            )
            .on_conflict_do_nothing()
        )
        item = _find_item_locked(db, media_type, external_id)
        assert item is not None

    review = _find_review(db, user, item)
    if review is None:
        review = Review(user=user, media_item_id=item.id)
        db.add(review)
    review.would_recommend = data.would_recommend
    review.hours_played = None if data.hours_played is None else round(data.hours_played, 1)
    review.updated_at = datetime.now(UTC)
    for key, given in data.scores.items():
        if key not in review.scores:
            review.scores[key] = ReviewScore(category=key)
        review.scores[key].score = given.score
        review.scores[key].text = given.text
    db.commit()
    return review


def delete_review(db: Session, user: User, media_type: MediaType, external_id: str) -> None:
    """Delete the user's review. Does nothing if there isn't one."""
    item = _find_item_locked(db, media_type, external_id)
    review = _find_review(db, user, item) if item else None
    if review is not None:
        db.delete(review)
    db.commit()


def _find_item_locked(db: Session, media_type: MediaType, external_id: str) -> MediaItem | None:
    """Find the item and lock its row until we commit.

    The lock makes simultaneous saves take turns. Without it, a double-click could make two
    requests both see "no review yet" and both try to create one.
    """
    return db.scalar(
        select(MediaItem)
        .where(MediaItem.media_type == media_type, MediaItem.external_id == external_id)
        .with_for_update()
    )


def _find_review(db: Session, user: User, item: MediaItem) -> Review | None:
    return db.scalar(
        select(Review).where(Review.user_id == user.id, Review.media_item_id == item.id)
    )
