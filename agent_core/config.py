from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_secret(value: str) -> str:
    return (
        value.replace("\u2028", "")
        .replace("\u2029", "")
        .replace("\ufeff", "")
        .strip()
    )


def read_env_file_value(key: str) -> Optional[str]:
    env_path = Path(".env")
    if not env_path.exists():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        current_key, value = line.split("=", 1)
        if current_key.strip() == key:
            return value.strip()
    return None


class Settings(BaseSettings):
    app_name: str = "AI Enthusiast Agent"
    api_prefix: str = "/api"
    environment: str = "development"
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@db:5432/ai_enthusiast"
    )
    redis_url: str = "redis://redis:6379/0"
    openai_api_key: str = "changeme"
    openai_model: str = "gpt-4.1-mini"
    github_token: str = ""
    github_auto_dispatch_enabled: bool = False
    github_dispatch_rate_limit: int = 2
    wallet_address: str = ""
    wallet_label: str = "operator-wallet"
    quest_live_mode: bool = False
    playwright_storage_state_path: str = ""
    playwright_user_data_dir: str = "playwright_profiles/man"
    telegram_bot_token: str = "changeme"
    telegram_channel_id: str = "@your_channel"
    telegram_user_chat_id: str = ""
    frontend_origin: str = "http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    file_openai_key = read_env_file_value("OPENAI_API_KEY")
    file_github_token = read_env_file_value("GITHUB_TOKEN")
    file_wallet_address = read_env_file_value("WALLET_ADDRESS")
    file_wallet_label = read_env_file_value("WALLET_LABEL")
    file_playwright_storage = read_env_file_value("PLAYWRIGHT_STORAGE_STATE_PATH")
    file_playwright_user_data_dir = read_env_file_value("PLAYWRIGHT_USER_DATA_DIR")
    file_telegram_token = read_env_file_value("TELEGRAM_BOT_TOKEN")
    file_telegram_channel = read_env_file_value("TELEGRAM_CHANNEL_ID")
    file_telegram_user_chat_id = read_env_file_value("TELEGRAM_USER_CHAT_ID")

    settings.openai_api_key = normalize_secret(file_openai_key or settings.openai_api_key)
    settings.github_token = normalize_secret(file_github_token or settings.github_token)
    settings.wallet_address = normalize_secret(file_wallet_address or settings.wallet_address)
    settings.wallet_label = normalize_secret(file_wallet_label or settings.wallet_label)
    settings.playwright_storage_state_path = normalize_secret(
        file_playwright_storage or settings.playwright_storage_state_path
    )
    settings.playwright_user_data_dir = normalize_secret(
        file_playwright_user_data_dir or settings.playwright_user_data_dir
    )
    settings.telegram_bot_token = normalize_secret(file_telegram_token or settings.telegram_bot_token)
    settings.telegram_channel_id = normalize_secret(file_telegram_channel or settings.telegram_channel_id)
    settings.telegram_user_chat_id = normalize_secret(file_telegram_user_chat_id or settings.telegram_user_chat_id)
    return settings
