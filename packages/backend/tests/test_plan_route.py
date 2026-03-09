"""
Tests for the POST /plan route and mock provider.
"""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from kipilot_backend.main import create_app


@pytest.fixture()
def app():
    return create_app()


@pytest.fixture()
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["provider"] == "mock"


# ---------------------------------------------------------------------------
# POST /plan — happy path with mock provider
# ---------------------------------------------------------------------------

VALID_PAYLOAD = {
    "prompt": "Add a 3.3V LDO regulator",
    "context": {
        "kicad_version": "9.0.1",
        "sheet_name": "Root",
        "existing_refs": ["J1"],
        "existing_net_names": ["GND", "VCC"],
    },
}


async def test_plan_mock_returns_200(client):
    resp = await client.post("/plan", json=VALID_PAYLOAD)
    assert resp.status_code == 200


async def test_plan_mock_response_shape(client):
    resp = await client.post("/plan", json=VALID_PAYLOAD)
    data = resp.json()

    assert data["provider"] == "mock"
    plan = data["plan"]

    assert "summary" in plan
    assert isinstance(plan["summary"], str)
    assert len(plan["summary"]) > 0

    assert "components" in plan
    assert isinstance(plan["components"], list)
    assert len(plan["components"]) > 0

    assert "nets" in plan
    assert isinstance(plan["nets"], list)

    assert "warnings" in plan
    assert isinstance(plan["warnings"], list)


async def test_plan_mock_components_have_required_fields(client):
    resp = await client.post("/plan", json=VALID_PAYLOAD)
    data = resp.json()
    for comp in data["plan"]["components"]:
        assert "ref" in comp, f"Component missing 'ref': {comp}"
        assert "value" in comp, f"Component missing 'value': {comp}"


async def test_plan_mock_nets_have_members(client):
    resp = await client.post("/plan", json=VALID_PAYLOAD)
    data = resp.json()
    for net in data["plan"]["nets"]:
        assert "name" in net
        assert "members" in net
        for member in net["members"]:
            assert "ref" in member
            assert "pin" in member


# ---------------------------------------------------------------------------
# Validation — empty prompt should be rejected
# ---------------------------------------------------------------------------

async def test_plan_empty_prompt_rejected(client):
    bad_payload = {**VALID_PAYLOAD, "prompt": ""}
    resp = await client.post("/plan", json=bad_payload)
    assert resp.status_code == 422  # pydantic min_length=1


# ---------------------------------------------------------------------------
# Validation — missing context fields use defaults
# ---------------------------------------------------------------------------

async def test_plan_minimal_context(client):
    minimal = {
        "prompt": "Add a voltage divider",
        "context": {"kicad_version": "8.0.0"},
    }
    resp = await client.post("/plan", json=minimal)
    assert resp.status_code == 200
