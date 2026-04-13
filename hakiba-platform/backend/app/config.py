from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import json


class Settings(BaseSettings):
    DATABASE_URL: str = "mysql+asyncmy://root:jagoanHakiba123@db:3306/hakiba"
    ANTHROPIC_API_KEY: str = ""
    CORS_ORIGINS: List[str] = ["http://localhost:5173"]
    MAX_AGENT_TURNS: int = 10

    # Canva Connect API
    CANVA_CLIENT_ID: str = ""
    CANVA_CLIENT_SECRET: str = ""
    CANVA_ACCESS_TOKEN: str = ""

    # Local graphic storage (relative to /app in container)
    GRAPHIC_STORAGE_PATH: str = "/app/storage/graphics"
    UPLOAD_PATH: str = "/app/storage/uploads"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


settings = Settings()
