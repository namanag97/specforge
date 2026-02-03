"""Enterprise configuration management."""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
OUTPUT_DIR = BASE_DIR / "output"
CACHE_DIR = BASE_DIR / "cache"

# Ensure directories exist
for dir_path in [DATA_DIR, LOGS_DIR, OUTPUT_DIR, CACHE_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )

    # Environment
    environment: str = Field(default="development", description="Environment: development, staging, production")
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # GLM Configuration
    glm_api_key: Optional[str] = Field(default=None, description="GLM API key")
    glm_base_url: str = Field(
        default="https://open.bigmodel.cn/api/paas/v4/",
        description="GLM API base URL"
    )
    glm_model: str = Field(default="glm-4-plus", description="GLM model name")
    glm_timeout: int = Field(default=60, description="API timeout in seconds")
    glm_max_retries: int = Field(default=3, description="Maximum retry attempts")

    # Token budgets per layer
    token_budget_business: int = Field(default=2000)
    token_budget_product: int = Field(default=3000)
    token_budget_technical: int = Field(default=3000)
    token_budget_implementation: int = Field(default=2000)

    # Confidence thresholds
    min_confidence_to_proceed: float = Field(default=0.7)
    probe_pass_boost: float = Field(default=0.1)
    probe_fail_penalty: float = Field(default=-0.2)
    max_refinements: int = Field(default=2)

    # Database
    database_url: str = Field(
        default=f"sqlite:///{DATA_DIR}/spec_agent.db",
        description="Database connection URL"
    )
    database_echo: bool = Field(default=False, description="Echo SQL queries")

    # Audit
    audit_enabled: bool = Field(default=True, description="Enable audit logging")
    audit_retention_days: int = Field(default=90, description="Audit log retention in days")

    # Cache
    cache_enabled: bool = Field(default=True, description="Enable response caching")
    cache_ttl: int = Field(default=3600, description="Cache TTL in seconds")

    # Rate limiting
    rate_limit_enabled: bool = Field(default=True)
    rate_limit_requests_per_minute: int = Field(default=60)

    # Export
    export_formats: list[str] = Field(
        default=["markdown", "pdf", "json"],
        description="Available export formats"
    )

    # API (if enabled)
    api_enabled: bool = Field(default=False)
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_workers: int = Field(default=4)

    # Observability
    metrics_enabled: bool = Field(default=True)
    metrics_endpoint: Optional[str] = Field(default=None)

    @property
    def token_budgets(self) -> dict:
        """Get token budgets as dict."""
        return {
            "business": self.token_budget_business,
            "product": self.token_budget_product,
            "technical": self.token_budget_technical,
            "implementation": self.token_budget_implementation
        }

    def validate_api_key(self) -> bool:
        """Validate that API key is set."""
        if not self.glm_api_key:
            self.glm_api_key = os.environ.get("GLM_API_KEY")
        return self.glm_api_key is not None

    def get_db_path(self) -> Path:
        """Get database file path."""
        if self.database_url.startswith("sqlite"):
            db_path = self.database_url.replace("sqlite:///", "")
            return Path(db_path)
        return None


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get settings instance."""
    return settings


def reload_settings():
    """Reload settings from environment."""
    global settings
    settings = Settings()
    return settings
