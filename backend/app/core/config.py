from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "DairyPro"
    app_tagline: str = "Smart Dairy. Better Farming."
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = True
    default_language: Literal["gu", "hi", "en"] = "gu"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = "postgresql+psycopg://dairypro:dairypro_dev_password@localhost:5432/dairypro"
    test_database_url: str = (
        "postgresql+psycopg://dairypro:dairypro_dev_password@localhost:5432/dairypro_test"
    )

    @field_validator("database_url", "test_database_url", mode="before")
    @classmethod
    def normalize_postgres_scheme(cls, value: str) -> str:
        """Ensure Render/Heroku postgres:// or postgresql:// URLs use psycopg3."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value[len("postgres://") :]
            if value.startswith("postgresql://"):
                return "postgresql+psycopg://" + value[len("postgresql://") :]
        return value

    jwt_secret_key: str = Field(default="dev-only-insecure-secret-key-change-before-production-32chars")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    storage_backend: Literal["local", "s3"] = "local"
    local_upload_dir: str = "uploads"
    max_upload_size_mb: int = 5

    # External integration keys (empty = gracefully disabled/placeholder)
    google_oauth_client_id: str = ""
    google_maps_api_key: str = ""
    firebase_credentials_json: str = ""
    fcm_project_id: str = ""
    sms_provider: str = ""
    sms_api_key: str = ""
    sms_account_sid: str = ""
    sms_sender_id: str = ""
    sms_template_id: str = ""
    sms_webhook_url: str = ""
    payment_gateway: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        return Path(self.local_upload_dir)


settings = Settings()
