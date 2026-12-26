
import os

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "WorkForceIQ"
    database_url: str = "sqlite:///./workforceiq.db"
    secret_key: str = Field(min_length=32)

    cors_origins: str = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("DATABASE_URL must be configured.")

        value = value.strip()

        # Ensure PostgreSQL uses psycopg 3.
        if value.startswith("postgresql://"):
            value = value.replace(
                "postgresql://",
                "postgresql+psycopg://",
                1,
            )

        # Render must never silently use a local SQLite database.
        is_render = os.getenv("RENDER", "").lower() == "true"

        if is_render and value.startswith("sqlite"):
            raise ValueError(
                "Production requires PostgreSQL. "
                "Configure DATABASE_URL in Render."
            )

        if not (
            value.startswith("sqlite")
            or value.startswith("postgresql+psycopg://")
        ):
            raise ValueError(
                "DATABASE_URL must use SQLite or PostgreSQL with psycopg 3."
            )

        return value

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        if value == "development-secret-key":
            raise ValueError(
                "SECRET_KEY must be replaced with a secure random value."
            )

        if len(value.encode("utf-8")) < 32:
            raise ValueError(
                "SECRET_KEY must contain at least 32 bytes."
            )

        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


settings = Settings()
