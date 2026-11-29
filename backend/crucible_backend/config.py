"""Backend configuration loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://crucible:crucible@localhost:5432/crucible"
    crucible_embedding_backend: str = "deterministic"
    cors_origins: str = "*"


settings = Settings()
