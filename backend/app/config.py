from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    SECRET_KEY: str = "change-me-to-a-long-random-secret-key"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = "postgresql+asyncpg://ticket_hunter:ticket_hunter_dev@localhost:5432/ticket_hunter"
    DATABASE_URL_SYNC: str = "postgresql+psycopg://ticket_hunter:ticket_hunter_dev@localhost:5432/ticket_hunter"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    BOT_TOKEN: str = ""
    BOT_USERNAME: str = "ticket_hunter_bot"
    WEBAPP_URL: str = ""
    ADMIN_TELEGRAM_IDS: str = ""
    SUPPORT_USERNAME: str = "@ticket_hunter_support"

    ADMIN_EMAIL: str = "admin@tickethunter.local"
    ADMIN_PASSWORD: str = "admin12345"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:80,http://localhost"

    TIMEPAD_API_TOKEN: str = ""
    TIMEPAD_API_BASE_URL: str = "https://api.timepad.ru/v1"
    ENABLE_MOCK_SOURCE: bool = True

    DEFAULT_CHECK_INTERVAL_SECONDS: int = 60
    DEFAULT_STARS_PRICE: int = 250
    DEFAULT_RUB_REFERENCE_PRICE: int = 399
    EVENT_REDIRECT_BASE_URL: str = "http://localhost/api/v1/redirect"

    PRIVACY_POLICY_URL: str = "http://localhost/api/v1/legal/privacy"
    TERMS_OF_SERVICE_URL: str = "http://localhost/api/v1/legal/terms"

    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7

    @property
    def cors_origins_list(self) -> List[str]:
        return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]

    @property
    def admin_telegram_ids_list(self) -> List[int]:
        ids: List[int] = []
        for raw in self.ADMIN_TELEGRAM_IDS.split(","):
            raw = raw.strip()
            if raw.isdigit():
                ids.append(int(raw))
        return ids


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
