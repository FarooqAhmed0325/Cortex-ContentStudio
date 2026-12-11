"""Application settings, loaded from environment variables and the backend/.env file."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT_DIR = BACKEND_DIR / "app" / "storage" / "exports"


class Settings(BaseSettings):
    """All configuration lives here. Secrets come from the environment, never from code."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Cortex ContentStudio"
    environment: str = "development"

    # Required: the app refuses to start without these.
    database_url: str
    jwt_secret: str

    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    bcrypt_rounds: int = 12
    allow_registration: bool = True

    cors_origins: str = "http://localhost:5173"

    # AI provider (Groq). The key is optional at startup so the rest of the app
    # still works; generation returns a clear error if it is missing.
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    llm_temperature: float = 0.7
    llm_timeout_seconds: float = 60.0
    llm_max_tokens: int = 8192
    llm_max_retries: int = 1

    export_dir: Optional[Path] = None

    # --- Multi-tenancy -------------------------------------------------
    # Base URL of the React app; used to build the link inside invitation emails.
    frontend_url: str = "http://localhost:5173"
    invitation_expire_hours: int = 168  # 7 days

    # Outgoing email (SMTP). Leave smtp_host empty to disable email entirely:
    # invitations are still created and the owner gets a link to share manually.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True  # STARTTLS on port 587; set false only for a local test server

    @field_validator("database_url")
    @classmethod
    def _normalise_database_url(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("DATABASE_URL must not be empty")
        # Plain "postgresql://" would make SQLAlchemy look for psycopg2.
        # This project uses psycopg 3, so select that driver explicitly.
        if value.startswith("postgresql://"):
            value = value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("jwt_secret")
    @classmethod
    def _check_jwt_secret(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError(
                "JWT_SECRET must be at least 32 characters. Generate one with: "
                'python -c "import secrets; print(secrets.token_urlsafe(48))"'
            )
        return value

    @field_validator("bcrypt_rounds")
    @classmethod
    def _check_bcrypt_rounds(cls, value: int) -> int:
        if not 4 <= value <= 16:
            raise ValueError("BCRYPT_ROUNDS must be between 4 and 16")
        return value

    @field_validator("invitation_expire_hours")
    @classmethod
    def _check_invitation_hours(cls, value: int) -> int:
        if not 1 <= value <= 24 * 30:
            raise ValueError("INVITATION_EXPIRE_HOURS must be between 1 and 720")
        return value

    @field_validator("export_dir", mode="before")
    @classmethod
    def _empty_export_dir_is_none(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def export_path(self) -> Path:
        """Absolute directory where export files are stored."""
        path = self.export_dir or DEFAULT_EXPORT_DIR
        if not path.is_absolute():
            path = BACKEND_DIR / path
        return path.resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from the environment
