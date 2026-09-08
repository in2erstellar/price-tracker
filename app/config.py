from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/prices.db"
    scrape_interval_minutes: int = 30
    request_timeout_seconds: int = 20
    max_retries: int = 3
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    user_agent: str = (
        "PriceTracker/1.0 (+https://github.com/example/price-tracker; portfolio demo)"
    )
    testing: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
