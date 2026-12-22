from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Project metadata
    PROJECT_NAME: str = "DataPilot - Natural Language to SQL Analytics Agent"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TIMEOUT_SECONDS: int = 30
    OPENAI_MAX_RETRIES: int = 2
    OPENAI_MAX_TOKENS: int = 1024
    ALLOW_MOCK_LLM: bool = True

    # Database Configuration
    DATABASE_URL: str = "sqlite:///./datapilot.db"
    READONLY_DATABASE_URL: str = ""
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    SCHEMA_CACHE_TTL_SECONDS: int = 300

    # Query Safety & Resource Limits
    MAX_RESULT_ROWS: int = 100
    QUERY_TIMEOUT_SECONDS: int = 10
    MAX_SQL_CORRECTION_ATTEMPTS: int = 3

    # Security / Access Control
    API_AUTH_TOKEN: str = ""
    READ_ONLY_DEMO_MODE: bool = False
    RATE_LIMIT_PER_MINUTE: int = 30
    DAILY_QUERY_LIMIT: int = 200

    # CORS Configuration
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:3000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        if isinstance(v, (list, tuple)):
            return [str(i).strip() for i in v if str(i).strip()]
        return []

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "production"

    @property
    def is_mock_llm(self) -> bool:
        """Determines if the LLM engine operates in mock mode (disabled in production unless explicitly allowed)."""
        key = (self.OPENAI_API_KEY or "").strip().lower()
        key_missing = not key or key in ("mock", "none", "test")
        if self.is_production and not self.ALLOW_MOCK_LLM:
            return False
        return key_missing

    @property
    def effective_readonly_db_url(self) -> str:
        """Returns read-only DB url. In production, refuses to fall back silently to read-write DATABASE_URL."""
        if self.READONLY_DATABASE_URL and self.READONLY_DATABASE_URL.strip():
            return self.READONLY_DATABASE_URL.strip()
        if self.is_production:
            raise ValueError(
                "READONLY_DATABASE_URL must be explicitly configured in production."
            )
        return self.DATABASE_URL


settings = Settings()
