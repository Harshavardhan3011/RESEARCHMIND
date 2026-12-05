"""Centralized, environment-driven configuration.

Credentials are read from the server environment only and are never exposed to
the frontend. Configuration is validated during application startup.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    researchmind_llm_api_key: str = Field(default="", alias="RESEARCHMIND_LLM_API_KEY")
    researchmind_llm_model: str = Field(default="", alias="RESEARCHMIND_LLM_MODEL")
    researchmind_llm_base_url: str = Field(
        default="https://api.openai.com/v1", alias="RESEARCHMIND_LLM_BASE_URL"
    )
    researchmind_embedding_model_path: str = Field(
        default="", alias="RESEARCHMIND_EMBEDDING_MODEL_PATH"
    )

    database_url: str = Field(default="sqlite:///./researchmind.db", alias="DATABASE_URL")
    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")
    max_upload_size_mb: int = Field(default=20, alias="MAX_UPLOAD_SIZE_MB", ge=1)

    @property
    def cors_origin_list(self) -> list[str]:
        """Return the configured CORS origins as a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        """Return the maximum upload size in bytes."""
        return self.max_upload_size_mb * 1024 * 1024

    def validate_config(self) -> None:
        """Validate configuration; raise ValueError when it is unusable."""
        if not self.database_url.strip():
            raise ValueError("DATABASE_URL must be configured.")
        if self.max_upload_size_mb < 1:
            raise ValueError("MAX_UPLOAD_SIZE_MB must be at least 1.")
        for origin in self.cors_origin_list:
            if "*" in origin:
                raise ValueError(
                    "CORS_ORIGINS must list explicit origins, not a wildcard."
                )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()