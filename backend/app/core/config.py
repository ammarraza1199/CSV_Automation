"""
GENQUANTAA CSV Copilot — Application Configuration
All settings read from environment variables or .env file.
"""
from __future__ import annotations

import secrets
from typing import Any, Literal

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


_KNOWN_INSECURE_SECRETS = {
    "local-dev-secret-key-genquantaa-csv-copilot-2026",
    "insecure-dev-secret-key-change-in-production",
    "secret",
    "changeme",
    "development",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -- Application --
    APP_ENV: Literal["development", "staging", "production"] = "development"
    APP_SECRET_KEY: str = "local-dev-secret-key-genquantaa-csv-copilot-2026"
    APP_DEBUG: bool = False
    ALLOWED_ORIGINS: list[str] | str = ["http://localhost:5173", "http://localhost:3000"]

    @field_validator("APP_SECRET_KEY", mode="after")
    @classmethod
    def validate_secret_key(cls, v: str, info: Any) -> str:
        # Check weak/insecure key only in non-development environments
        # We defer env-based check to model_post_init since we can't
        # access other fields in a field validator reliably
        return v

    def model_post_init(self, __context: Any) -> None:
        """Validate security configuration after all fields are set."""
        if self.APP_ENV in ("production", "staging"):
            if self.APP_SECRET_KEY in _KNOWN_INSECURE_SECRETS:
                raise RuntimeError(
                    f"FATAL STARTUP ERROR: Insecure default APP_SECRET_KEY detected "
                    f"in APP_ENV='{self.APP_ENV}'. "
                    "Set APP_SECRET_KEY to a cryptographically random string of at least 32 characters. "
                    "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
                )
            if len(self.APP_SECRET_KEY) < 32:
                raise RuntimeError(
                    f"FATAL STARTUP ERROR: APP_SECRET_KEY is too short ({len(self.APP_SECRET_KEY)} chars) "
                    f"for APP_ENV='{self.APP_ENV}'. Minimum 32 characters required."
                )

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                import json
                try:
                    parsed = json.loads(v)
                    if isinstance(parsed, list):
                        return [str(o).strip() for o in parsed]
                except Exception:
                    pass
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    # -- Database --
    DATABASE_TYPE: Literal["sql", "mongodb"] = "sql"
    DATABASE_URL: str = "postgresql+asyncpg://csvcopilot:csvcopilot@localhost:5432/csvcopilot"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # -- MongoDB Database Configuration --
    MONGODB_URL: str = "mongodb://localhost:27017/csvcopilot"
    MONGODB_DB_NAME: str = "csvcopilot"

    # Sync URL for Alembic
    @property
    def DATABASE_URL_SYNC(self) -> str:
        return self.DATABASE_URL.replace("+asyncpg", "")

    # -- Redis --
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # -- Storage --
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    LOCAL_STORAGE_PATH: str = "./uploads"
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY_ID: str = "minioadmin"
    S3_SECRET_ACCESS_KEY: str = "minioadmin"
    S3_BUCKET_NAME: str = "csvcopilot-documents"
    S3_REGION: str = "us-east-1"

    # -- Auth --
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # -- AI --
    AI_PROVIDER: Literal["mock", "openai", "anthropic", "azure_openai", "google"] = "mock"
    OPENAI_API_KEY: str = ""
    OPENAI_ORG_ID: str = ""
    ANTHROPIC_API_KEY: str = ""
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_VERSION: str = "2024-02-01"
    GOOGLE_API_KEY: str = ""
    AI_DEFAULT_MODEL: str = "gemini-flash-lite-latest"
    AI_EXTRACTION_MODEL: str = "gemini-flash-lite-latest"
    AI_RISK_MODEL: str = "gemini-flash-lite-latest"
    AI_TEST_MODEL: str = "gemini-flash-lite-latest"
    AI_REPORT_MODEL: str = "gemini-flash-lite-latest"

    # -- Document Processing --
    OCR_ENABLED: bool = False
    MAX_UPLOAD_SIZE_MB: int = 50
    ALLOWED_DOCUMENT_TYPES: list[str] = ["pdf", "docx", "xlsx", "txt", "png", "jpg", "jpeg", "tiff"]

    @field_validator("ALLOWED_DOCUMENT_TYPES", mode="before")
    @classmethod
    def parse_doc_types(cls, v: str | list) -> list[str]:
        if isinstance(v, str):
            return [t.strip().lower() for t in v.split(",")]
        return v

    # -- Security --
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT: str = "100/minute"
    MALWARE_SCAN_ENABLED: bool = False
    MALWARE_SCAN_URL: str = ""

    # -- Logging --
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: Literal["json", "console"] = "console"

    FIRST_ADMIN_EMAIL: str = "admin@genquantaa.com"
    FIRST_ADMIN_PASSWORD: str = "TestPass123!"
    FIRST_ADMIN_NAME: str = "System Administrator"

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


settings = Settings()
