"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Multi-Agent Enterprise Platform"
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8741
    app_secret_key: str = Field(
        default="dev-only-change-me-in-production-please-use-long-secret",
        min_length=16,
    )
    log_level: str = "INFO"
    default_locale: str = "zh-CN"

    database_url: str = (
        "postgresql+psycopg://maep:maep_dev_password@127.0.0.1:5432/maep"
    )
    langgraph_checkpoint_url: str = (
        "postgresql://maep:maep_dev_password@127.0.0.1:5432/maep"
    )
    orchestration_use_memory_checkpointer: bool = False

    mem0_mode: str = "library"  # library | platform | disabled
    mem0_api_key: str = ""

    ragflow_base_url: str = "http://localhost:9380"
    ragflow_api_key: str = ""
    ragflow_timeout_seconds: int = 30

    langfuse_enabled: bool = False
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_base_url: str = "http://localhost:3000"

    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:3847,http://127.0.0.1:3847"

    # P6 recovery / governance
    task_max_retries: int = 2
    task_default_timeout_seconds: int = 1800
    approval_required_for_external_tools: bool = True

    @field_validator("app_secret_key")
    @classmethod
    def secret_not_placeholder_in_prod(cls, value: str, info):  # type: ignore[no-untyped-def]
        # Soft check: only warn via length; production hardening in P6.
        if len(value) < 16:
            raise ValueError("APP_SECRET_KEY must be at least 16 characters")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
