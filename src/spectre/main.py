"""FastAPI entrypoint for Spectre HUD."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ValidationError

from spectre.config import Settings, load_settings
from spectre.hub import HudHub
from spectre.schemas import WsCommand
from spectre.telemetry.base import TelemetrySource
from spectre.telemetry.serial_source import SerialTelemetrySource
from spectre.telemetry.simulator import SimulatorTelemetrySource

STATIC_DIR = Path(__file__).resolve().parent / "static"


class PinAuthRequest(BaseModel):
    """PIN verification payload for /remote authentication."""

    pin: str


def _build_telemetry_source(cfg: Settings) -> TelemetrySource:
    if cfg.telemetry_source == "simulator":
        return SimulatorTelemetrySource()
    if cfg.telemetry_source == "serial":
        return SerialTelemetrySource(port=cfg.serial_port, baudrate=cfg.serial_baud)
    raise ValueError(f"Unsupported TELEMETRY_SOURCE: {cfg.telemetry_source}")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build configured FastAPI instance with shared HudHub."""
    cfg = settings or load_settings()
    hub = HudHub(settings=cfg, source=_build_telemetry_source(cfg))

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

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket, role: str = "remote", pin: str | None = None) -> None:
        if not await hub.connect(ws, role=role, pin=pin):
            return
        try:
            while True:
                raw = await ws.receive_json()
                try:
                    cmd = WsCommand.model_validate(raw)
                except ValidationError:
                    await ws.send_json({"type": "error", "detail": "Invalid command"})
                    continue
                await hub.apply_command(cmd)
        except WebSocketDisconnect:
            hub.disconnect(ws)

    @app.get("/", include_in_schema=False)
    async def root_redirect() -> RedirectResponse:
        return RedirectResponse(url="/hud/")

    app.mount("/hud", StaticFiles(directory=STATIC_DIR / "hud", html=True, check_dir=False), name="hud")
    app.mount("/remote", StaticFiles(directory=STATIC_DIR / "remote", html=True, check_dir=False), name="remote")
    return app


app = create_app()
