"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = ROOT_DIR / "backend" / "data" / "paytm_mix.db"


class Settings(BaseSettings):
    """Runtime settings for the Paytm Merchant Mix Experiment Engine."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    default_random_seed: int = 20261215

    # LLM Abstraction settings (defaults to deterministic local engine)
    copilot_provider: str = "local"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    copilot_model: str = "gemini-2.5-flash"

    @property
    def sqlite_path(self) -> Path:
        """Extract local SQLite file path when using a sqlite:/// URL."""
        if self.database_url.startswith("sqlite:///"):
            raw = self.database_url.replace("sqlite:///", "", 1)
            path = Path(raw)
            if not path.is_absolute():
                path = ROOT_DIR / path
            return path
        return DEFAULT_DB_PATH

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
