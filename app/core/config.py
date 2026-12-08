"""Application configuration management for Oceania.

Production-hardened settings supporting environment variables, configurable
timeouts, storage paths, limits, and security controls.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Oceania system configuration parameters."""

    # Application Core
    APP_NAME: str = "Oceania"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"  # "development" | "production" | "testing"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    SECRET_KEY: str = "oceania-dev-secret-key-change-in-production"

    # Paths (Dynamically resolved from project root)
    BASE_DIR: Path = BASE_DIR
    STATIC_DIR: Path = BASE_DIR / "app" / "static"
    TEMPLATES_DIR: Path = BASE_DIR / "app" / "templates"
    DATA_DIR: Path = BASE_DIR / "data"
    CACHE_DIR: Path = BASE_DIR / "cache"
    EXPORTS_DIR: Path = BASE_DIR / "data" / "exports"

    # Limits & Timeouts
    REQUEST_TIMEOUT_SECONDS: float = 30.0
    AI_REQUEST_TIMEOUT_SECONDS: float = 15.0
    RETRY_COUNT: int = 3
    MAX_SYNCHRONOUS_QUERY_RECORDS: int = 2500
    MAX_EXPORT_FILE_SIZE_MB: int = 50
    EXPORT_RETENTION_HOURS: int = 24
    CITATION_CACHE_TTL_SECONDS: float = 3600.0

    # CORS & Security
    ALLOWED_ORIGINS: List[str] = ["*"]
    ENABLE_DETAILED_ERRORS: bool = True

    # Copernicus & ARGO credentials / endpoints (Environment variable backed)
    CESIUM_ION_ACCESS_TOKEN: str = ""
    COPERNICUS_MARINE_USERNAME: str = ""
    COPERNICUS_MARINE_PASSWORD: str = ""
    ARGO_ERDDAP_URL: str = "https://erddap.ifremer.fr/erddap"
    REDIS_URL: str = "redis://127.0.0.1:6379/0"

    # Ocean AI & Conversational Intelligence Layer
    LLM_PROVIDER: str = "grok"
    GROK_API_KEY: str = ""
    XAI_API_KEY: str = ""
    GROK_MODEL: str = "grok-2-latest"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.6-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: Optional[str] = None
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


settings = Settings()

# Ensure standard directories exist safely
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.CACHE_DIR.mkdir(parents=True, exist_ok=True)
settings.EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
