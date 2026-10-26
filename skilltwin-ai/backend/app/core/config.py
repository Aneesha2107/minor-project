"""Application configuration loaded from environment variables.

Configuration is validated at import time so that a misconfigured deployment
fails fast with an actionable error instead of surprising behaviour later.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Core ---------------------------------------------------------------
    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./skilltwin.db"
    secret_key: str = "change-me-in-production-dev-only-secret-key"
    access_token_expire_minutes: int = 60 * 24 * 7

    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:3000"
    cookie_secure: bool = False

    # --- AI -----------------------------------------------------------------
    ai_provider: str = "mock"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_timeout_seconds: int = 45

    # --- Jobs ---------------------------------------------------------------
    job_provider: str = "mock"
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "in"
    job_refresh_interval_hours: int = 12
    enable_scheduler: bool = False

    # --- Uploads ------------------------------------------------------------
    max_resume_size_mb: int = 5
    resume_storage_dir: str = "./storage/resumes"

    # --- Assessment execution ----------------------------------------------
    sql_statement_timeout_ms: int = 3000
    sql_max_rows: int = 1000

    # --- Bootstrap admin ----------------------------------------------------
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""

    @field_validator("job_refresh_interval_hours")
    @classmethod
    def _min_interval(cls, v: int) -> int:
        return max(1, v)

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        if self.frontend_url and self.frontend_url not in origins:
            origins.append(self.frontend_url)
        return origins

    @property
    def enabled_job_providers(self) -> list[str]:
        return [p.strip().lower() for p in self.job_provider.split(",") if p.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def max_resume_size_bytes(self) -> int:
        return self.max_resume_size_mb * 1024 * 1024

    def public_summary(self) -> dict[str, object]:
        """Safe subset of config for diagnostics endpoints (no secrets)."""
        return {
            "app_env": self.app_env,
            "database_backend": "sqlite" if self.is_sqlite else "postgresql",
            "ai_provider": self.ai_provider,
            "ai_configured": bool(self.ai_api_key) or self.ai_provider == "mock",
            "job_providers": self.enabled_job_providers,
            "adzuna_configured": bool(self.adzuna_app_id and self.adzuna_app_key),
            "scheduler_enabled": self.enable_scheduler,
            "cookie_secure": self.cookie_secure,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
