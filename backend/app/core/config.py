from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore", case_sensitive=False)

    app_env: str = "development"
    app_secret_key: str = "development-only-secret-key-change-me"
    database_url: str = "sqlite:///./campus-dev.db"
    session_cookie_secure: bool = False
    session_ttl_minutes: int = Field(default=480, ge=15, le=10080)
    cors_origins: str = "http://localhost,http://localhost:5173"
    max_upload_bytes: int = Field(default=5_242_880, ge=1024, le=20_971_520)
    login_max_failures: int = Field(default=5, ge=3, le=20)
    login_lock_minutes: int = Field(default=15, ge=1, le=1440)
    seed_demo: bool = False
    system_admin_initial_password: str | None = None
    demo_password: str = "Campus-Demo-2026!"

    @field_validator("cors_origins")
    @classmethod
    def reject_wildcard_cors(cls, value: str) -> str:
        if "*" in value:
            raise ValueError("CORS wildcard is not allowed")
        return value

    @model_validator(mode="after")
    def validate_production(self) -> "Settings":
        if self.app_env == "production":
            if len(self.app_secret_key) < 32 or "change-me" in self.app_secret_key:
                raise ValueError("Production APP_SECRET_KEY must be a strong secret")
            if not self.session_cookie_secure:
                raise ValueError("Production cookies must be Secure")
            if self.seed_demo:
                raise ValueError("Demo data cannot be seeded in production")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

