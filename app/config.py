"""All tunable settings live here. Any field can be overridden by an environment variable."""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # SecretStr keeps the key out of logs, reprs and tracebacks.
    gemini_api_key: SecretStr = SecretStr("")

    # Models. Prices are USD per 1M tokens, paid tier, checked on 2026-12-28 at
    # https://ai.google.dev/gemini-api/docs/pricing - update them with the model.
    llm_model: str = "gemini-3.5-flash-lite"
    llm_input_price: float = 0.30
    llm_output_price: float = 2.50
    embedding_model: str = "gemini-embedding-2"
    embedding_price: float = 0.20
    embedding_dimensions: int = 768
    thinking_level: str = "minimal"

    # Gemini call behaviour
    request_timeout_s: float = 30.0
    max_attempts: int = Field(default=4, ge=1)
    backoff_base_s: float = 1.0
    backoff_max_s: float = 20.0
    max_concurrency: int = Field(default=5, ge=1)

    # Retrieval
    chunk_words: int = 150
    chunk_overlap_words: int = 30
    top_k: int = 4

    # Input limits
    max_answer_chars: int = 5_000
    max_source_chars: int = 40_000
    max_sources: int = 5
    max_claims: int = 15

    # Abuse protection
    rate_limit_per_minute: int = 10
    daily_check_limit: int = 200
    # Number of reverse proxies in front of the app that append to X-Forwarded-For.
    # 0 means "ignore the header", which is right for local use.
    trusted_proxy_hops: int = 0

    # Result cache
    cache_size: int = 256
    cache_ttl_s: int = 3600

    github_url: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
