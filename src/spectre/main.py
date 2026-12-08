"""FastAPI entrypoint for Spectre HUD."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

from spectre.config import Settings, load_settings
from spectre.hub import HudHub
from spectre.telemetry.simulator import SimulatorTelemetrySource


class PinAuthRequest(BaseModel):
    """PIN verification payload for /remote authentication."""

    pin: str


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build configured FastAPI instance with shared HudHub."""
    cfg = settings or load_settings()
    if cfg.telemetry_source != "simulator":
        raise ValueError(f"Unsupported TELEMETRY_SOURCE in Spec 001: {cfg.telemetry_source}")
    hub = HudHub(settings=cfg, source=SimulatorTelemetrySource())

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        await hub.start()
        try:
            yield
        finally:
            await hub.stop()

    app = FastAPI(title="Spectre HUD", version="0.1.0", lifespan=lifespan)
    app.state.hub = hub

    @app.get("/api/health")
    async def health() -> dict[str, object]:
        return {
            "status": "ok",
            "source": hub.state.source,
            "mode": hub.state.active_mode,
            "pin_configured": cfg.pin_configured,
        }

    @app.post("/api/auth")
    async def authenticate(body: PinAuthRequest) -> dict[str, bool]:
        if not cfg.verify_pin(body.pin):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid PIN")
        return {"authenticated": True}

    return app


app = create_app()
