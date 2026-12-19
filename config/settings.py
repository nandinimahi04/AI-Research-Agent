
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application
    app_name: str = "AI Research Agent"
    app_version: str = "1.0.0"
    environment: Literal["development", "production"] = "development"

    # LLM
    llm_provider: Literal["groq", "ollama"] = "groq"

    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-120b"

    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2:latest"

    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    llm_timeout: int = Field(default=60, ge=5, le=300)
    max_output_tokens: int = Field(default=2500, ge=100, le=8000)

    # Tavily
    tavily_api_key: SecretStr | None = None
    tavily_max_results: int = Field(default=3, ge=1, le=10)

    # Agent
    max_iterations: int = Field(default=4, ge=1, le=10)
    max_searches: int = Field(default=2, ge=1, le=5)
    max_extractions: int = Field(default=2, ge=1, le=5)
    max_extracted_chars: int = Field(default=3500, ge=500, le=10000)

    # API
    api_host: str = "0.0.0.0"
    api_port: int = Field(default=8000, ge=1, le=65535)
    api_timeout: int = Field(default=180, ge=10, le=600)

    # API Security
    api_auth_token: SecretStr | None = None
    api_rate_limit_requests: int = Field(default=30, ge=1, le=1000)
    api_rate_limit_window: int = Field(default=60, ge=1, le=3600)

    # Streamlit
    backend_url: str = "http://localhost:8000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
