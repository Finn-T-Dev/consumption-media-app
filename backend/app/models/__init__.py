"""SQLAlchemy ORM models. Every schema change needs an Alembic migration.

Import every model here so `Base.metadata` (and therefore Alembic autogenerate)
knows about all tables.
"""

from app.models.media_item import MediaItem
from app.models.review import Review, ReviewScore
from app.models.user import User

__all__ = ["MediaItem", "Review", "ReviewScore", "User"]
