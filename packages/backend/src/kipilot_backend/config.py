"""
Application settings via pydantic-settings.

All values can be overridden by environment variables or a .env file
in the working directory.  Variable names are uppercased automatically.

Example .env:
    PROVIDER=mock
    BACKEND_HOST=127.0.0.1
    BACKEND_PORT=8000
    OPENAI_API_KEY=sk-...
"""

from __future__ import annotations

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Which LLM provider to use
    provider: Literal["mock", "openai", "ollama"] = "mock"

    # Server bind address (used by the run() entry-point)
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000

    # OpenAI settings (required when provider=openai)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"

    # Ollama settings (required when provider=ollama)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5-coder:14b"


# Module-level singleton — import this in routes and providers
settings = Settings()
