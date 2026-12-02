from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # IBM ICA. Same variable names as the other lab apps.
    ibm_ica_endpoint: str = ""
    ibm_ica_api_key: str = ""
    ibm_ica_model_id: str = "claude-opus-5-5"
    # Retried once when the primary model's reply is blocked by the content filter
    ibm_ica_fallback_model_id: str = "claude-sonnet-5"

    # A detailed scene is several thousand tokens of JSON, so allow a long call
    llm_timeout_seconds: int = 240
    # Total cap, thinking included. The model reasons first and, uncapped, used all 14000 tokens
    # on that and returned an empty reply (finish_reason=length).
    scene_max_output_tokens: int = 18000
    scene_thinking_budget_tokens: int = 3000

    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
