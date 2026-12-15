"""Typed application settings, loaded from environment variables / backend/.env."""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    rawg_api_key: str
    jwt_secret: str

    @field_validator("database_url")
    @classmethod
    def use_psycopg3_driver(cls, value: str) -> str:
        """SQLAlchemy treats a bare 'postgresql://' URL as the old psycopg2 driver.

        We use psycopg 3, so rewrite the scheme to 'postgresql+psycopg://'.
        """
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value


@lru_cache
def get_settings() -> Settings:
    """Build settings once and reuse them (also easy to override in tests)."""
    return Settings()  # values come from the environment / .env
