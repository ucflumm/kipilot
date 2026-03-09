"""
Mock provider
~~~~~~~~~~~~~
Returns a hardcoded SchematicPlan regardless of the prompt.

This is the first working slice — it lets the full plugin → backend →
preview flow be tested without any external services.
"""

from __future__ import annotations

from kipilot_schemas.api import PlanRequest
from kipilot_schemas.ir import Component, Net, NetMember, SchematicPlan

from kipilot_backend.providers.base import LLMProvider

# ---------------------------------------------------------------------------
# Hardcoded plan — a minimal 3.3 V LDO regulator circuit
# ---------------------------------------------------------------------------

_MOCK_PLAN = SchematicPlan(
    summary=(
        "3.3 V LDO regulator using AMS1117-3.3, with input/output decoupling "
        "capacitors and a power-good LED indicator."
    ),
    components=[
        Component(
            ref="U1",
            value="AMS1117-3.3",
            symbol="Regulator_Linear:AMS1117-3.3",
            footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
            description="3.3 V LDO linear voltage regulator, 1 A output",
            properties={"datasheet": "https://www.advanced-monolithic.com/pdf/ds1117.pdf"},
        ),
        Component(
            ref="C1",
            value="10 µF",
            symbol="Device:C",
            footprint="Capacitor_SMD:C_0805_2012Metric",
            description="Input bulk decoupling capacitor",
        ),
        Component(
            ref="C2",
            value="10 µF",
            symbol="Device:C",
            footprint="Capacitor_SMD:C_0805_2012Metric",
            description="Output bulk decoupling capacitor",
        ),
        Component(
            ref="C3",
            value="100 nF",
            symbol="Device:C",
            footprint="Capacitor_SMD:C_0402_1005Metric",
            description="Output high-frequency bypass capacitor",
        ),
        Component(
            ref="R1",
            value="1 kΩ",
            symbol="Device:R",
            footprint="Resistor_SMD:R_0402_1005Metric",
            description="Current-limiting resistor for power LED",
        ),
        Component(
            ref="D1",
            value="LED green",
            symbol="Device:LED",
            footprint="LED_SMD:LED_0402_1005Metric",
            description="Power-good indicator LED",
        ),
    ],
    nets=[
        Net(
            name="VIN",
            members=[
                NetMember(ref="U1", pin="IN"),
                NetMember(ref="C1", pin="1"),
            ],
        ),
        Net(
            name="GND",
            members=[
                NetMember(ref="U1", pin="GND"),
                NetMember(ref="C1", pin="2"),
                NetMember(ref="C2", pin="2"),
                NetMember(ref="C3", pin="2"),
                NetMember(ref="D1", pin="K"),
            ],
        ),
        Net(
            name="+3V3",
            members=[
                NetMember(ref="U1", pin="OUT"),
                NetMember(ref="C2", pin="1"),
                NetMember(ref="C3", pin="1"),
                NetMember(ref="R1", pin="1"),
            ],
        ),
        Net(
            name="LED_ANODE",
            members=[
                NetMember(ref="R1", pin="2"),
                NetMember(ref="D1", pin="A"),
            ],
        ),
    ],
    warnings=[
        "Verify VIN does not exceed 15 V (AMS1117 absolute maximum).",
        "Place C2 and C3 as close as possible to U1 output pin.",
        "Add ESD protection on VIN if connecting to an external connector.",
    ],
)


class MockProvider(LLMProvider):
    """Returns the hardcoded mock plan for any prompt."""

    @property
    def name(self) -> str:
        return "mock"

    async def generate_plan(self, request: PlanRequest) -> SchematicPlan:  # noqa: ARG002
        # In a real provider this would call an LLM.
        # For now, return the static plan regardless of the prompt.
        return _MOCK_PLAN
