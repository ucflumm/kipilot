"""Provider package — exports the factory function used by the app."""

from __future__ import annotations

from kipilot_backend.config import settings
from kipilot_backend.providers.base import LLMProvider


def get_provider() -> LLMProvider:
    """
    Instantiate and return the configured LLM provider.

    Provider is chosen by the PROVIDER environment variable (default: mock).
    """
    match settings.provider:
        case "mock":
            from kipilot_backend.providers.mock import MockProvider

            return MockProvider()

        case "openai":
            from kipilot_backend.providers.openai_provider import OpenAIProvider

            if not settings.openai_api_key:
                raise RuntimeError(
                    "PROVIDER=openai requires OPENAI_API_KEY to be set."
                )
            return OpenAIProvider(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
            )

        case "ollama":
            from kipilot_backend.providers.ollama_provider import OllamaProvider

            return OllamaProvider(
                base_url=settings.ollama_base_url,
                model=settings.ollama_model,
            )

        case _:
            raise RuntimeError(
                f"Unknown provider '{settings.provider}'. "
                "Valid values: mock, openai, ollama"
            )
