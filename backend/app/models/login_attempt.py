from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class LoginAttempt(Base):
    """A recent login that hasn't succeeded. See app/login_limit.py.

    `username` is whatever was typed, so it is not a foreign key: the account may not exist.
    """

    __tablename__ = "login_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Wider than users.username because lower-casing can make some characters longer.
    username: Mapped[str] = mapped_column(String(100))
    ip_address: Mapped[str] = mapped_column(String(64), index=True)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
