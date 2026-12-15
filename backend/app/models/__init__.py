"""SQLAlchemy ORM models. Every schema change needs an Alembic migration.

Import every model here so `Base.metadata` (and therefore Alembic autogenerate)
knows about all tables.
"""

from app.models.user import User

__all__ = ["User"]
