import json
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    chroma_persist_directory: str = "./storage/chroma"
    confidence_threshold: float = Field(default=0.72, ge=0.0, le=1.0)
    max_conversation_messages: int = Field(default=10, ge=2, le=100)
    cors_origins: str = '["http://localhost:5173", "http://127.0.0.1:5173"]'
    database_path: str = "./storage/support.db"
    admin_username: str = "admin"
    admin_password: str = "change-me"
    auth_secret: str = "change-this-development-secret"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_cors_origins() -> list[str]:
    value = get_settings().cors_origins
    try:
        origins = json.loads(value)
        return origins if isinstance(origins, list) else []
    except json.JSONDecodeError:
        return [origin.strip() for origin in value.split(",") if origin.strip()]
