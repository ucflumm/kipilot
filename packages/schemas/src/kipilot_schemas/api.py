"""
API contract models
~~~~~~~~~~~~~~~~~~~~
Request and response types for the POST /plan endpoint.

These are kept separate from the IR so that transport concerns
(versioning, provider metadata) don't bleed into the domain model.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from kipilot_schemas.ir import SchematicPlan


class KiCadContext(BaseModel):
    """Runtime context collected from the running KiCad instance."""

    kicad_version: str = Field(
        ...,
        description="KiCad version string, e.g. '9.0.1'",
    )
    sheet_name: str | None = Field(
        None,
        description="Active schematic sheet name, if available",
    )
    existing_refs: list[str] = Field(
        default_factory=list,
        description="Reference designators already present on the board/schematic",
    )
    existing_net_names: list[str] = Field(
        default_factory=list,
        description="Net names already present on the board",
    )


class PlanRequest(BaseModel):
    """Body of POST /plan."""

    prompt: str = Field(
        ...,
        min_length=1,
        description="Free-text user prompt describing the desired circuit",
    )
    context: KiCadContext = Field(
        ...,
        description="KiCad context collected by the plugin",
    )


class PlanResponse(BaseModel):
    """Response from POST /plan."""

    plan: SchematicPlan = Field(
        ...,
        description="The generated schematic plan",
    )
    provider: str = Field(
        ...,
        description="Which LLM provider produced this response, e.g. 'mock'",
    )
    model: str | None = Field(
        None,
        description="Specific model used, e.g. 'gpt-4o' or 'llama3'",
    )
