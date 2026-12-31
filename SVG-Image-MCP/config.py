from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent
# Absolute path, so it works whatever directory Claude Code launches the server from
_ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    ibm_ica_endpoint: str = ""
    ibm_ica_api_key: str = ""
    ibm_ica_model_id: str = "claude-sonnet-5-5"
    # Retried once when the primary model's reply is blocked by the content filter
    ibm_ica_fallback_model_id: str = "claude-sonnet-5"

    # Where each job's folder (SVGs + PNGs) is written
    output_dir: Path = PROJECT_ROOT / "output"
    # Browser renders running at the same time
    max_parallel_renders: int = 2
    # Token budget for one SVG reply
    svg_max_tokens: int = 12000

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("output_dir", mode="before")
    @classmethod
    def _expand_output_dir(cls, value):
        # accept ~ and stray quotes; an empty value falls back to the default
        if isinstance(value, str):
            value = value.strip().strip("\"'").strip()
            if not value:
                return PROJECT_ROOT / "output"
            return Path(value).expanduser()
        return value

    @property
    def llm_configured(self) -> bool:
        return bool(self.ibm_ica_endpoint and self.ibm_ica_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
