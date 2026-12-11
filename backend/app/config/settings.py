from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ZRXPLAY"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = "dev-only-change-in-production-zrxplay-mtrx-tech-secret-key-2026"
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = "sqlite:///./zrxplay_dev.db"
    REDIS_URL: str = ""

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    SUPER_ADMIN_EMAIL: str = "admin@mtrxtech.local"
    SUPER_ADMIN_PASSWORD: str = ""
    SUPER_ADMIN_NAME: str = "MTRX Super Admin"

    ROOM_DEFAULT_EXPIRY_HOURS: int = 6
    MAX_PLAYERS_PER_ROOM_LIMIT: int = 200

    @property
    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
