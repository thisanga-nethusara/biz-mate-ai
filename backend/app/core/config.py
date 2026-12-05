"""Application settings loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the BizMate AI FastAPI backend."""

    app_name: str = "BizMate AI API"
    app_env: str = "development"
    debug: bool = False
    frontend_origin: str = "http://localhost:3000"
    app_base_url: str = ""

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_receipts_bucket: str = "receipts"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    resend_api_key: str = ""
    resend_from_email: str = "BizMate AI <onboarding@resend.dev>"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        """Return configured CORS origins from comma-separated FRONTEND_ORIGIN."""
        origins = [origin.strip() for origin in self.frontend_origin.split(",") if origin.strip()]
        return origins or ["http://localhost:3000"]

    @property
    def public_app_url(self) -> str:
        """Return the primary frontend URL used for links in transactional emails."""
        base = self.app_base_url.strip() or self.cors_origins[0]
        return base.rstrip("/")

    @property
    def supabase_configured(self) -> bool:
        """Return True when required Supabase URL and keys are populated."""
        return bool(self.supabase_url and self.supabase_anon_key)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
