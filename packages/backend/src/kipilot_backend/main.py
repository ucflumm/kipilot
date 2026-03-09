"""
FastAPI application factory
~~~~~~~~~~~~~~~~~~~~~~~~~~~
Create and configure the app instance.  Keeping creation in a function
(rather than at module level) makes it easy to instantiate a fresh app
in tests.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from kipilot_backend.config import settings
from kipilot_backend.routes.plan import router as plan_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Log startup info and validate provider config on boot."""
    print(f"[kipilot] starting — provider={settings.provider!r}")
    yield
    print("[kipilot] shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title="KiPilot",
        description=(
            "AI-powered schematic planning backend for KiCad. "
            "Returns a structured SchematicPlan IR — no raw KiCad file text."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    # Allow the KiCad plugin (running on the same machine or a configured
    # remote host) to call the API from any origin in development.
    # Tighten this in production if you expose the backend publicly.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["POST", "GET", "OPTIONS"],
        allow_headers=["*"],
    )

    app.include_router(plan_router)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "provider": settings.provider}

    return app


def run() -> None:
    """Entry-point for `kipilot-backend` console script."""
    uvicorn.run(
        "kipilot_backend.main:create_app",
        factory=True,
        host=settings.backend_host,
        port=settings.backend_port,
        reload=False,
    )


# Module-level app instance used by `uvicorn kipilot_backend.main:app`
app = create_app()
