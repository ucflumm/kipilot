"""
Ollama provider
~~~~~~~~~~~~~~~
Sends the user prompt to a local Ollama instance via its HTTP API
and parses the response into a SchematicPlan.

Requires:
    PROVIDER=ollama
    OLLAMA_BASE_URL=http://localhost:11434  (default)
    OLLAMA_MODEL=qwen2.5-coder:14b         (default)
"""

from __future__ import annotations

import json
import logging

import httpx
from pydantic import ValidationError

from kipilot_schemas.api import PlanRequest
from kipilot_schemas.ir import SchematicPlan

from kipilot_backend.providers.base import LLMProvider

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# System prompt — instructs the LLM to return a valid SchematicPlan JSON
# ---------------------------------------------------------------------------

_SCHEMA_JSON = json.dumps(SchematicPlan.model_json_schema(), indent=2)

SYSTEM_PROMPT = f"""\
You are KiPilot, an expert electronics design assistant.
The user will describe a circuit they want to build.  Your job is to
produce a **schematic plan** — a structured JSON object that lists every
component, the nets that connect them, and any design warnings.

You MUST respond with a single JSON object that conforms EXACTLY to the
following JSON-Schema:

```json
{_SCHEMA_JSON}
```

Rules:
- Every component MUST have a unique `ref` (reference designator).
- Use standard KiCad symbol library paths when you know them
  (e.g. "Device:R", "Device:C", "Regulator_Linear:AMS1117-3.3").
  If you are unsure, leave `symbol` as null.
- Use standard KiCad footprint library paths when appropriate
  (e.g. "Resistor_SMD:R_0402_1005Metric").
  If you are unsure, leave `footprint` as null.
- Every pin that carries a signal must appear in exactly one net.
- Include practical warnings about voltages, thermal limits, placement, etc.
- Do NOT wrap the JSON in markdown fences or add any text outside the JSON.
- Respond ONLY with the JSON object, nothing else.
"""


def _build_user_message(request: PlanRequest) -> str:
    """Build the user message from the prompt and KiCad context."""
    parts: list[str] = []

    ctx = request.context
    parts.append(f"KiCad version: {ctx.kicad_version}")

    if ctx.sheet_name:
        parts.append(f"Sheet: {ctx.sheet_name}")

    if ctx.existing_refs:
        parts.append(
            f"Existing references on the board (do NOT reuse these): "
            f"{', '.join(ctx.existing_refs)}"
        )

    if ctx.existing_net_names:
        parts.append(
            f"Existing net names (reuse where appropriate): "
            f"{', '.join(ctx.existing_net_names)}"
        )

    parts.append(f"\nUser request:\n{request.prompt}")

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Provider implementation
# ---------------------------------------------------------------------------

# Timeout for the Ollama HTTP request — local LLMs can be slow on first load
_REQUEST_TIMEOUT = 120.0  # seconds


class OllamaProvider(LLMProvider):
    """
    Ollama local LLM provider.

    Sends a chat completion request to the Ollama HTTP API and parses
    the JSON response into a SchematicPlan.  On a parse/validation failure,
    retries once by feeding the error back to the model.
    """

    def __init__(self, base_url: str, model: str = "qwen2.5-coder:14b") -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model

    @property
    def name(self) -> str:
        return "ollama"

    @property
    def model(self) -> str | None:
        return self._model

    async def generate_plan(self, request: PlanRequest) -> SchematicPlan:
        user_message = _build_user_message(request)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

        raw_text = await self._chat(messages)

        # First attempt to parse
        first_error: Exception | None = None
        try:
            return self._parse(raw_text)
        except (json.JSONDecodeError, ValidationError) as exc:
            first_error = exc
            logger.warning("First Ollama response failed validation, retrying: %s", exc)

        # Retry: append the failed response and the error, ask to fix
        messages.append({"role": "assistant", "content": raw_text})
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Your previous response was not valid JSON or did not match "
                    f"the required schema.  Error:\n\n{first_error}\n\n"
                    f"Please try again.  Return ONLY the corrected JSON object."
                ),
            },
        )

        raw_text = await self._chat(messages)

        # Second attempt — let exceptions propagate
        try:
            return self._parse(raw_text)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(
                f"Ollama returned invalid JSON after retry. "
                f"Raw response (first 500 chars): {raw_text[:500]!r}"
            ) from exc

    # ----- internal helpers ------------------------------------------------

    async def _chat(self, messages: list[dict[str, str]]) -> str:
        """Send a chat request to Ollama and return the assistant content."""
        url = f"{self._base_url}/api/chat"
        payload = {
            "model": self._model,
            "messages": messages,
            "format": "json",
            "stream": False,
        }

        try:
            async with httpx.AsyncClient(timeout=_REQUEST_TIMEOUT) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
        except httpx.ConnectError as exc:
            raise ConnectionError(
                f"Cannot connect to Ollama at {self._base_url}. "
                f"Is Ollama running?  (ollama serve)"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Ollama returned HTTP {exc.response.status_code}: "
                f"{exc.response.text[:300]}"
            ) from exc

        data = resp.json()
        content: str = data.get("message", {}).get("content", "")
        if not content:
            raise ValueError("Ollama returned an empty response.")
        return content

    @staticmethod
    def _parse(raw_text: str) -> SchematicPlan:
        """Parse raw LLM text into a validated SchematicPlan."""
        # Strip any accidental markdown fences the model might add
        text = raw_text.strip()
        if text.startswith("```"):
            # Remove opening fence (with optional language tag) and closing fence
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)

        return SchematicPlan.model_validate_json(text)
