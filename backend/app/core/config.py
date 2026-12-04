from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
SAMPLE_AUDIT_PATH = BACKEND_DIR / "fixtures" / "sample_audit_axe.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: Literal["mock"] = "mock"
    llm_timeout_seconds: float = Field(default=30, gt=0)
    llm_retry_delay_seconds: float = Field(default=0.5, ge=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
