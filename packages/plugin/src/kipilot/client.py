"""
HTTP client for kipilot plugin
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Two implementations are provided:

  UrllibClient  — uses stdlib urllib only; safe inside KiCad 8's embedded
                  Python where third-party packages may not be available.

  HttpxClient   — uses httpx (async); available when KiCad 9 manages the
                  plugin venv and installs dependencies.

``get_client()`` auto-selects the right implementation based on whether
httpx is importable.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Protocol


# ---------------------------------------------------------------------------
# Type alias for the raw plan payload (plain dict)
# ---------------------------------------------------------------------------

PlanDict = dict[str, Any]


class CopilotClientError(Exception):
    """Raised when the backend returns an error or is unreachable."""


# ---------------------------------------------------------------------------
# Protocol (structural type) — both clients satisfy this
# ---------------------------------------------------------------------------

class CopilotClientProtocol(Protocol):
    def request_plan(self, prompt: str, context: dict[str, Any], backend_url: str) -> PlanDict:
        """Send a PlanRequest and return the raw PlanResponse dict."""
        ...


# ---------------------------------------------------------------------------
# urllib-based client (stdlib, KiCad 8 safe)
# ---------------------------------------------------------------------------

class UrllibClient:
    """Synchronous HTTP client using only the Python standard library."""

    def request_plan(
        self,
        prompt: str,
        context: dict[str, Any],
        backend_url: str,
    ) -> PlanDict:
        payload = json.dumps({"prompt": prompt, "context": context}).encode()
        url = backend_url.rstrip("/") + "/plan"

        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            body = exc.read().decode(errors="replace")
            raise CopilotClientError(
                f"Backend returned HTTP {exc.code}: {body}"
            ) from exc
        except urllib.error.URLError as exc:
            raise CopilotClientError(
                f"Could not reach backend at {url}: {exc.reason}"
            ) from exc


# ---------------------------------------------------------------------------
# httpx-based client (KiCad 9 venv)
# ---------------------------------------------------------------------------

class HttpxClient:
    """Synchronous HTTP client using httpx — richer error messages."""

    def request_plan(
        self,
        prompt: str,
        context: dict[str, Any],
        backend_url: str,
    ) -> PlanDict:
        try:
            import httpx  # noqa: PLC0415 — intentional lazy import
        except ImportError as exc:  # pragma: no cover
            raise CopilotClientError(
                "httpx is not available; falling back to UrllibClient."
            ) from exc

        url = backend_url.rstrip("/") + "/plan"
        try:
            response = httpx.post(
                url,
                json={"prompt": prompt, "context": context},
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            raise CopilotClientError(
                f"Backend returned HTTP {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise CopilotClientError(
                f"Could not reach backend at {url}: {exc}"
            ) from exc


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def get_client() -> UrllibClient | HttpxClient:
    """Return the best available HTTP client implementation."""
    try:
        import httpx  # noqa: F401, PLC0415
        return HttpxClient()
    except ImportError:
        return UrllibClient()
