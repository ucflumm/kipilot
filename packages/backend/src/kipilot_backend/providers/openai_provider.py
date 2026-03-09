"""
OpenAI provider (stub)
~~~~~~~~~~~~~~~~~~~~~~
Sends the user prompt to the OpenAI chat completions API and asks the
model to respond with a JSON SchematicPlan.

NOT YET IMPLEMENTED — raises NotImplementedError until wired up.
Set PROVIDER=mock to use the working mock instead.
"""

from __future__ import annotations

from kipilot_schemas.api import PlanRequest
from kipilot_schemas.ir import SchematicPlan

from kipilot_backend.providers.base import LLMProvider


class OpenAIProvider(LLMProvider):
    """
    OpenAI chat completions provider.

    Requires:
        PROVIDER=openai
        OPENAI_API_KEY=sk-...
        OPENAI_MODEL=gpt-4o   (optional, default in config.py)

    Implementation notes (for when you wire this up):
    - Import `openai` and create an `AsyncOpenAI` client.
    - Build a system prompt that describes the SchematicPlan JSON schema
      (use SchematicPlan.model_json_schema()).
    - Pass the user prompt as the human turn.
    - Parse the JSON response with SchematicPlan.model_validate_json().
    - Handle retries / malformed JSON gracefully.
    """

    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        self._api_key = api_key
        self._model = model

    @property
    def name(self) -> str:
        return "openai"

    @property
    def model(self) -> str | None:
        return self._model

    async def generate_plan(self, request: PlanRequest) -> SchematicPlan:
        raise NotImplementedError(
            "OpenAI provider is not yet implemented. "
            "Set PROVIDER=mock to use the mock provider."
        )
