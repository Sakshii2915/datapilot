import os
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MOCK_KEY_SENTINELS = {"mock", "none", "", "test"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Project metadata
    PROJECT_NAME: str = "DataPilot - Natural Language to SQL Analytics Agent"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = "development"

    # LLM Provider Configuration ("auto", "groq", "openai", "mock")
    # "auto" prefers Groq if GROQ_API_KEY is configured, then OpenAI, then Mock Mode.
    LLM_PROVIDER: str = "auto"
    LLM_TIMEOUT_SECONDS: float = 30.0
    LLM_MAX_RETRIES: int = 1

    # Groq Free-Tier Configuration (OpenAI-compatible endpoint)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-20b"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"

    # Optional OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TIMEOUT_SECONDS: float = 30.0
    OPENAI_MAX_RETRIES: int = 1

    # Database Configuration
    DATABASE_URL: str = (
        "sqlite:////tmp/datapilot.db" if os.environ.get("VERCEL") else "sqlite:///./datapilot.db"
    )
    READONLY_DATABASE_URL: str = ""

    # Query Safety & Resource Limits
    MAX_RESULT_ROWS: int = 100
    QUERY_TIMEOUT_SECONDS: int = 10
    MAX_SQL_CORRECTION_ATTEMPTS: int = 3

    # CORS Configuration
    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:5173", "http://localhost:3000", "*"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, tuple)):
            return list(v)
        return ["*"]

    @staticmethod
    def _has_real_key(val: str) -> bool:
        return bool(val and val.strip().lower() not in MOCK_KEY_SENTINELS)

    @property
    def has_groq_key(self) -> bool:
        return self._has_real_key(self.GROQ_API_KEY)

    @property
    def has_openai_key(self) -> bool:
        return self._has_real_key(self.OPENAI_API_KEY)

    @property
    def resolved_llm_provider(self) -> str:
        """
        Resolves the active LLM provider ('groq', 'openai', or 'mock').
        If LLM_PROVIDER is explicitly set to 'groq' or 'openai', returns that provider
        even if its key is missing (so it reports Unavailable instead of falling back to Mock).
        """
        configured = (self.LLM_PROVIDER or "auto").strip().lower()
        if configured in ("groq", "openai", "mock"):
            return configured
        # "auto": prefer Groq, then OpenAI, then Mock
        if self.has_groq_key:
            return "groq"
        if self.has_openai_key:
            return "openai"
        return "mock"

    @property
    def is_mock_llm(self) -> bool:
        """Determines if the LLM engine should operate in documented mock mode."""
        return self.resolved_llm_provider == "mock"

    @property
    def effective_readonly_db_url(self) -> str:
        """Returns read-only DB url, falling back to DATABASE_URL if not explicitly configured."""
        if self.READONLY_DATABASE_URL and self.READONLY_DATABASE_URL.strip():
            return self.READONLY_DATABASE_URL.strip()
        return self.DATABASE_URL


settings = Settings()
