from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # IBM ICA. Same variable names as the other lab projects.
    ibm_ica_endpoint: str = ""
    ibm_ica_api_key: str = ""
    ibm_ica_model_id: str = "claude-sonnet-5-5"

    # Finished videos land here; empty means ~/Downloads
    output_dir: str = ""
    max_upload_gb: int = 8
    sample_frames: int = 6
    # x264 quality for the re-encode (14 is visually lossless)
    video_crf: int = 14
    video_preset: str = "medium"
    # Each detected box is grown by this fraction on every side before removal
    box_padding: float = 0.15

    model_config = SettingsConfigDict(env_file=str(_BACKEND_DIR / ".env"), env_file_encoding="utf-8", extra="ignore")

    @property
    def work_dir(self) -> Path:
        path = _BACKEND_DIR / "work"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def downloads_dir(self) -> Path:
        path = Path(self.output_dir).expanduser() if self.output_dir else Path.home() / "Downloads"
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
