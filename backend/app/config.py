"""Typed application settings, loaded from environment variables / backend/.env."""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    database_url: str
    rawg_api_key: str
    tmdb_api_key: str
    jwt_secret: str
    # Only send the session cookie over HTTPS. Browsers such as Chrome and Firefox make an
    # exception for http://localhost; set COOKIE_SECURE=false if yours doesn't (Safari).
    cookie_secure: bool = True

    @field_validator("jwt_secret")
    @classmethod
    def require_strong_secret(cls, value: str) -> str:
        """Anyone who can guess this secret can log in as any user, so refuse weak ones."""
        if len(value) < 32 or value.startswith("generate-with"):
            raise ValueError(
                "JWT_SECRET must be a random value of at least 32 characters. Generate one with: "
                'python -c "import secrets; print(secrets.token_urlsafe(32))"'
            )
        return value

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
