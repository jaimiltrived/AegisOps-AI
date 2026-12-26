from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    APP_NAME: str = "AegisOps AI"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite:///./aegisops_dev.db"

    # Security / JWT
    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-me-32-chars-min"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Phase 2: Monitoring Integrations
    PROMETHEUS_URL: str = "http://localhost:9090"
    LOKI_URL: str = "http://localhost:3100"
    DOCKER_HOST: str | None = None
    HEALTH_CHECK_INTERVAL_SECONDS: int = 30
    HEALTH_CHECK_TIMEOUT_SECONDS: float = 5.0

    # Phase 4: AI Root Cause Analysis (Ollama)
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_TIMEOUT_SECONDS: float = 30.0

    # Phase 5: Controlled Self-Healing Engine
    RECOVERY_EMERGENCY_DISABLE: bool = False
    RECOVERY_EXECUTION_TIMEOUT_SECONDS: int = 15

    # Phase 6: GitHub Webhook Security
    GITHUB_WEBHOOK_SECRET: str | None = None

    # Phase 4/9: Kubernetes Integration
    KUBECONFIG_PATH: str | None = None
    K8S_NAMESPACE: str = "default"

    # Automation Engine Scheduler
    AUTOMATION_SCHEDULER_ENABLED: bool = True
    AUTOMATION_SCHEDULER_TICK_SECONDS: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
