"""
Ollama provider (stub)
~~~~~~~~~~~~~~~~~~~~~~
Sends the user prompt to a local Ollama instance via its HTTP API.

NOT YET IMPLEMENTED — raises NotImplementedError until wired up.
Set PROVIDER=mock to use the working mock instead.
"""

from __future__ import annotations

from kipilot_schemas.api import PlanRequest
from kipilot_schemas.ir import SchematicPlan

from kipilot_backend.providers.base import LLMProvider


class OllamaProvider(LLMProvider):
    """
    Ollama local LLM provider.

    Requires:
        PROVIDER=ollama
        OLLAMA_BASE_URL=http://localhost:11434  (default)
        OLLAMA_MODEL=llama3                     (default)

    Implementation notes (for when you wire this up):
    - POST to {OLLAMA_BASE_URL}/api/chat with model + messages.
    - Use the `format=json` parameter to request a JSON response.
    - Build a system prompt describing the SchematicPlan JSON schema.
    - Parse the JSON response with SchematicPlan.model_validate_json().
    - Stream=False keeps the implementation simple for now.
    """

    def __init__(self, base_url: str, model: str = "llama3") -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model

    @property
    def name(self) -> str:
        return "ollama"

    @property
    def model(self) -> str | None:
        return self._model

    async def generate_plan(self, request: PlanRequest) -> SchematicPlan:
        raise NotImplementedError(
            "Ollama provider is not yet implemented. "
            "Set PROVIDER=mock to use the mock provider."
        )
