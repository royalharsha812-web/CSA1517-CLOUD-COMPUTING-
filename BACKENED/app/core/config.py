"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings for ClientPulse Analytics backend."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = Field(default="development", pattern="^(development|staging|production|test)$")
    APP_NAME: str = "ClientPulse Analytics"
    APP_VERSION: str = "2.0.0"
    API_PREFIX: str = "/api"
    LOG_LEVEL: str = "INFO"
    PORT: int = 8000

    # Primary relational database (PostgreSQL)
    DATABASE_URL: str = "postgresql+psycopg://clientpulse_user:CHANGE_ME@127.0.0.1:5432/clientpulse_db"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_ECHO: bool = False

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Object/file storage provider: local filesystem or Google Cloud Storage
    STORAGE_PROVIDER: str = Field(default="local", pattern="^(local|gcs)$")
    UPLOAD_DIR: str = "uploads"
    MODEL_DIR: str = "artifacts/models"

    # Limits & thresholds
    MAX_UPLOAD_SIZE_MB: int = 20
    RISK_THRESHOLD_LOW: float = 0.30
    RISK_THRESHOLD_HIGH: float = 0.65
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 180

    # Optional Google Cloud Storage settings (never required for local PostgreSQL dev)
    GCP_PROJECT_ID: str = ""
    GCS_BUCKET_NAME: str = ""
    GOOGLE_APPLICATION_CREDENTIALS: str = ""

    @model_validator(mode="after")
    def validate_database(self) -> "Settings":
        db_url = (self.DATABASE_URL or "").strip()
        if not db_url:
            raise ValueError("DATABASE_URL is required and cannot be empty.")

        # Normalize PaaS postgres:// or plain postgresql:// URLs to psycopg3 driver
        if db_url.startswith("postgres://"):
            db_url = "postgresql+psycopg://" + db_url[len("postgres://") :]
        elif db_url.startswith("postgresql://"):
            db_url = "postgresql+psycopg://" + db_url[len("postgresql://") :]
        self.DATABASE_URL = db_url

        is_postgres = db_url.startswith("postgresql")
        is_test_sqlite = self.APP_ENV == "test" and db_url.startswith("sqlite")
        if not is_postgres and not is_test_sqlite:
            raise ValueError(
                "Invalid DATABASE_URL: must be a PostgreSQL connection string "
                "(e.g., postgresql+psycopg://user:password@localhost:5432/clientpulse_db)."
            )

        if self.APP_ENV == "production" and "CHANGE_ME" in db_url:
            raise ValueError("DATABASE_URL contains a placeholder password in production.")

        return self

    @property
    def ENVIRONMENT(self) -> str:
        return self.APP_ENV

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["http://localhost:5173"]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def resolve_path(self, relative_or_abs: str) -> Path:
        p = Path(relative_or_abs)
        if p.is_absolute():
            return p
        return (BACKEND_ROOT / p).resolve()

    @property
    def upload_dir(self) -> Path:
        return self.resolve_path(self.UPLOAD_DIR)

    @property
    def model_dir(self) -> Path:
        return self.resolve_path(self.MODEL_DIR)


@lru_cache
def get_settings() -> Settings:
    return Settings()
