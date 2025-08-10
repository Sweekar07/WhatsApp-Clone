from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
import os

class Settings(BaseSettings):
    app_name: str = "WhatsApp Clone API"
    version: str = "1.0.0"
    mongodb_url: str = os.environ.get("MONGODB_URL")
    cors_allow_origins: list[str] = [
        os.environ.get("FRONTEND_URL"),
        "http://localhost:3000",  # For local development
        "http://localhost:5173",  # For Vite dev server
    ]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["*"]
    cors_allow_headers: list[str] = ["*"]

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

@lru_cache
def get_settings() -> Settings:
    return Settings()
