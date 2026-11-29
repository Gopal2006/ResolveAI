"""Application settings loaded from environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Typed application settings."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Environment
    environment: Literal["development", "staging", "production", "test"] = "development"
    log_level: str = "info"
    app_name: str = "ResolveAI API"
    api_v1_prefix: str = "/api/v1"
    backend_public_url: str = "http://localhost:8000"

    # Database
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/resolveai"
    internal_database_url: str = ""

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Auth / JWT
    jwt_secret: str = "dev-insecure-jwt-secret-change-in-production-32bytes"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    auth_cookie_name: str = "resolveai_access_token"
    session_secret: str = "dev-insecure-session-secret-change-in-production"
    bcrypt_rounds: int = 12

    # Object Storage (Supabase Storage S3-compatible or local fallback in dev/test)
    storage_backend: Literal["s3", "local"] = "s3"
    storage_bucket: str = "resolveai-evidence"
    storage_endpoint: str = "https://s3.amazonaws.com"
    storage_access_key_id: str = ""
    storage_secret_access_key: str = ""
    storage_region: str = "ap-south-1"
    local_storage_dir: str = "./.local_storage"
    upload_intent_expiry_seconds: int = 600
    export_download_expiry_seconds: int = 600

    # Limits
    max_upload_size_bytes: int = 25 * 1024 * 1024  # 25 MB
    max_documents_per_case: int = 50
    max_pdf_pages: int = 100

    # LLM Provider (Groq)
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_timeout_seconds: float = 45.0
    groq_max_retries: int = 3

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimensions: int = 384

    # CORS
    cors_allowed_origins: str = "http://localhost:3000"

    # Rate limits (requests per window)
    rate_limit_global_requests: int = 120
    rate_limit_global_window_seconds: int = 60
    rate_limit_auth_requests: int = 20
    rate_limit_auth_window_seconds: int = 60
    rate_limit_ai_requests: int = 10
    rate_limit_ai_window_seconds: int = 60
    rate_limit_upload_requests: int = 30
    rate_limit_upload_window_seconds: int = 60

    # Demo seeding (when true, seeds evaluator demo account & cases on startup)
    seed_demo_data: bool = False

    @field_validator("jwt_secret", mode="before")
    @classmethod
    def ensure_safe_dev_jwt_secret(cls, value: str) -> str:
        """Avoid weak placeholder key in dev/test while preserving explicit secrets."""
        if not value or value.startswith("CHANGE_ME") or len(value) < 32:
            return "resolveai-dev-jwt-secret-key-minimum-32-bytes-long"
        return value

    @field_validator("database_url", "internal_database_url", mode="before")
    @classmethod
    def normalize_async_database_url(cls, value: str) -> str:
        """Ensure postgresql:// URLs use asyncpg driver for SQLAlchemy async."""
        if not value:
            return value
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+asyncpg://", 1)
        return value

    @model_validator(mode="after")
    def select_render_internal_db(self) -> "Settings":
        """Use Render internal DB URL automatically when running inside Render."""
        if (os.environ.get("RENDER") or os.environ.get("RENDER_SERVICE_ID")) and self.internal_database_url:
            self.database_url = self.internal_database_url
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def has_valid_s3_credentials(self) -> bool:
        return bool(
            self.storage_access_key_id
            and self.storage_secret_access_key
            and self.storage_access_key_id != "CHANGE_ME"
            and self.storage_secret_access_key != "CHANGE_ME"
        )

    @property
    def sync_database_url(self) -> str:
        """Synchronous URL for Alembic migrations."""
        return self.database_url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
