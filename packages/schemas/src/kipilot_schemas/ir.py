"""
Schematic Intermediate Representation (IR)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
These models describe a *plan* for a schematic — not raw KiCad file text.

A SchematicPlan is the canonical output of the AI backend and the input
to the KiCad plugin's preview dialog.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class NetMember(BaseModel):
    """One end of a net connection: a specific pin on a specific component."""

    ref: str = Field(..., description="Component reference, e.g. 'R1'")
    pin: str = Field(..., description="Pin number or name, e.g. '1' or 'GND'")


class Component(BaseModel):
    """A single schematic symbol / component."""

    ref: str = Field(..., description="Reference designator, e.g. 'U1'")
    value: str = Field(..., description="Component value, e.g. '10k' or 'AMS1117-3.3'")
    footprint: str | None = Field(
        None,
        description="Suggested KiCad footprint, e.g. 'Package_TO_SOT_SMD:SOT-223-3_TabPin2'",
    )
    symbol: str | None = Field(
        None,
        description="Suggested KiCad symbol, e.g. 'Device:R'",
    )
    description: str | None = Field(
        None,
        description="Human-readable description of the component's role in the circuit",
    )
    properties: dict[str, str] = Field(
        default_factory=dict,
        description="Extra key-value properties (datasheet URL, manufacturer PN, etc.)",
    )


class Net(BaseModel):
    """A named electrical net with its connected pins."""

    name: str = Field(..., description="Net name, e.g. 'VCC' or 'GND'")
    members: list[NetMember] = Field(
        default_factory=list,
        description="All pins that belong to this net",
    )


class SchematicPlan(BaseModel):
    """
    The top-level schematic plan returned by the AI backend.

    This is an *intermediate representation* — it describes what should be in
    a schematic without encoding any KiCad file format details.  A future
    step (not implemented here) would translate this IR into KiCad API calls
    or .kicad_sch modifications.
    """

    summary: str = Field(
        ...,
        description="One- or two-sentence description of the circuit being planned",
    )
    components: list[Component] = Field(
        default_factory=list,
        description="All components in the plan",
    )
    nets: list[Net] = Field(
        default_factory=list,
        description="All named nets and their connections",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal design notes or warnings the user should review",
    )
