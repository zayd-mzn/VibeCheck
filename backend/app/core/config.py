"""All runtime settings. Every field can be set by an environment variable."""
from __future__ import annotations

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class ExampleRepo(BaseModel):
    label: str
    url: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=False, extra="ignore", env_ignore_empty=True,
    )

    app_name: str = "VibeCheck"

    # LLM: any provider LangChain's init_chat_model knows, if its package is installed
    llm_provider: str = "google"
    llm_model: str = "gemini-3.1-flash-lite"
    llm_base_url: str = ""               # OpenAI-compatible servers (Ollama, OpenRouter, ...)
    llm_temperature: float | None = None  # unset: the provider's default
    llm_max_output_tokens: int = 16384
    llm_timeout: int = 180
    llm_retries: int = 3
    llm_retry_delay: float = 10.0        # seconds, doubles on each retry
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    google_api_key: str = ""

    # Redis
    redis_url: str = "redis://redis:6379/0"
    result_ttl_seconds: int = 3600
    share_ttl_seconds: int = 7 * 24 * 3600

    # Intake limits
    max_repo_size_mb: int = 50
    max_files: int = 500
    max_unzipped_mb: int = 200
    max_zip_entries: int = 20000
    scan_rate_limit_per_hour: int = 10   # per client IP; 0 disables
    clone_timeout: int = 120
    scan_timeout: int = 1200
    temp_dir: str = "/tmp/vibecheck"
    allowed_origins: str = ""            # only for a frontend on another origin

    # Analysis
    scanner_timeout: int = 180
    context_chars: int = 100_000         # code sent to the model per call
    max_taint_batches: int = 4           # calls used to cover a large codebase
    max_findings: int = 60
    verify_batch_size: int = 5
    report_batch_size: int = 12

    # Grading
    severity_weights: dict[str, int] = {"CRITICAL": 40, "HIGH": 15, "MEDIUM": 5, "LOW": 1}
    grade_limits: dict[str, int] = {"A": 0, "B": 15, "C": 35, "D": 60}  # above the last: F

    example_repos: list[ExampleRepo] = [
        ExampleRepo(label="Flask app", url="https://github.com/we45/Vulnerable-Flask-App"),
        ExampleRepo(label="Node.js app", url="https://github.com/appsecco/dvna"),
        ExampleRepo(label="C server", url="https://github.com/stephenbradshaw/vulnserver"),
    ]

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()
