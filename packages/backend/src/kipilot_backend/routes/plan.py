"""
POST /plan
~~~~~~~~~~~
Accepts a PlanRequest and returns a PlanResponse from the active provider.

Dependency injection keeps the provider swappable in tests.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from kipilot_schemas.api import PlanRequest, PlanResponse
from kipilot_backend.providers import get_provider
from kipilot_backend.providers.base import LLMProvider

router = APIRouter(prefix="/plan", tags=["plan"])


def provider_dep() -> LLMProvider:
    """FastAPI dependency that resolves the active provider."""
    return get_provider()


@router.post(
    "",
    response_model=PlanResponse,
    summary="Generate a schematic plan",
    description=(
        "Accepts a user prompt and KiCad context, returns a structured "
        "SchematicPlan via the configured LLM provider."
    ),
)
async def generate_plan(
    body: PlanRequest,
    provider: LLMProvider = Depends(provider_dep),
) -> PlanResponse:
    try:
        plan = await provider.generate_plan(body)
    except NotImplementedError as exc:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Provider error: {exc}",
        ) from exc

    return PlanResponse(
        plan=plan,
        provider=provider.name,
        model=provider.model,
    )
