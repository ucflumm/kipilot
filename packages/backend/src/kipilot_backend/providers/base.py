"""Abstract base class for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod

from kipilot_schemas.api import PlanRequest
from kipilot_schemas.ir import SchematicPlan


class LLMProvider(ABC):
    """
    All provider implementations must subclass this.

    The contract is intentionally narrow: receive a PlanRequest,
    return a SchematicPlan.  Transport, serialisation, and prompt
    engineering are provider-specific concerns.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier, e.g. 'mock', 'openai', 'ollama'."""
        ...

    @property
    def model(self) -> str | None:
        """Specific model used, e.g. 'gpt-4o'.  None for mock."""
        return None

    @abstractmethod
    async def generate_plan(self, request: PlanRequest) -> SchematicPlan:
        """
        Generate a SchematicPlan for the given PlanRequest.

        Must be async so that FastAPI can await it without blocking
        the event loop.
        """
        ...
