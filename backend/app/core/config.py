from __future__ import annotations
from typing import Literal
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    google_api_key: str = ""
    llm_provider: Literal["anthropic", "openai", "google"] = "google"
    llm_model: str = "gemini-1.5-flash"

    # Redis / Celery
    redis_url: str = "redis://redis:6379/0"

    # App
    max_repo_size_mb: int = 50
    max_files: int = 500
    temp_dir: str = "/tmp/vibecheck"
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    # Semgrep
    semgrep_timeout: int = 60

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
