"""Central environment configuration for the HELA API."""

import os
from functools import lru_cache


class Settings:
    def __init__(self) -> None:
        self.app_name = os.getenv("APP_NAME", "HELA Smart Sacco API")
        self.environment = os.getenv("APP_ENV", "development")
        self.database_url = self._database_url(
            os.getenv("DATABASE_URL", "sqlite:///./hela_dev.db")
        )
        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,https://hela.elyunolabs.com",
        )
        self.cors_origins = [item.strip() for item in raw_origins.split(",") if item.strip()]

    @staticmethod
    def _database_url(value: str) -> str:
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
