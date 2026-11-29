from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql://newslens:newslens@localhost:5432/newslens"

    openrouter_api_key: str = ""
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = ""
    llm_fallbacks: str = ""            # comma-separated model IDs
    llm_batch_size: int = 8            # articles per request
    llm_min_interval: float = 3.5      # seconds between requests (20/min limit)
    llm_max_requests: int = 40         # per run, protects the daily quota

    feed_interval: int = 600
    stage1_floor: float = 0.4          # tuned later
    rerank_floor: float = 0.6

settings = Settings()