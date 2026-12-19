from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class MediaItem(Base):
    """Something that has been reviewed. Created the first time anyone reviews it.

    The full details stay with the provider (RAWG for games, TMDB for movies). We keep
    just enough to list reviews without calling it.
    """

    __tablename__ = "media_items"
    __table_args__ = (UniqueConstraint("media_type", "external_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    media_type: Mapped[str] = mapped_column(String(20))  # a value from app.media.MediaType
    external_id: Mapped[str] = mapped_column(String(64))  # the provider's ID; text suits them all
    title: Mapped[str] = mapped_column(String(500))
    image_url: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
