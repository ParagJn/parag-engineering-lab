from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env lives one level up at the project root (Daily-Articles-Pages/.env)
_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    sap_client_id: str = ""
    sap_client_secret: str = ""
    sap_token_url: str = ""
    sap_api_url: str = ""
    sap_resource_group: str = "genius"
    sap_model_discovery_url: str = ""
    sap_anthropic_model: str = "anthropic--claude-4.7-opus"
    sap_gemini_model: str = "gemini-2.5-pro"
    sap_thinking_mode: str = "adaptive"
    sap_thinking_budget_tokens: int = 12000

    ibm_ica_endpoint: str = ""
    ibm_ica_api_key: str = ""
    ibm_ica_model_id: str = "claude-opus-5-5"
    ibm_ica_gemini_model_id: str = ""
    # Retried once when the primary Claude model's reply is blocked by the content filter
    ibm_ica_fallback_model_id: str = "claude-sonnet-5"

    # Where published editions live, e.g. https://paragjn.github.io/parag-engineering-lab/articles
    public_base_url: str = ""
    # Publisher name used in <title>/JSON-LD/footer, and an optional 1200x630 share image
    # (absolute URL, e.g. https://.../articles/og-cover.png). Omitted from the page when blank.
    site_name: str = "Morning Edition"
    og_image_url: str = ""

    # Research step: read the original articles before writing (set RESEARCH_ENABLED=false to skip)
    research_enabled: bool = True
    article_fetch_timeout: int = 12

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
