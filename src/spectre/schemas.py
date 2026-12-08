"""Data schemas and NDJSON serial contract for Spectre HUD."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ModeId = Literal["01", "02", "03", "04", "05"]
TelemetrySourceType = Literal["simulator", "serial"]
CommandAction = Literal["set_mode", "toggle_pause", "set_intensity", "reset", "ping"]

MODE_LABELS: dict[str, str] = {
    "01": "Sonar Wallhack (CSI)",
    "02": "Radar RF / Evil Twin",
    "03": "Teremin Visual",
    "04": "Honeypot Lab",
    "05": "Simulador Offline",
}


class TelemetryFrame(BaseModel):
    """Single telemetry packet matching the Spec 001/002 NDJSON serial contract."""

    v: Literal[1] = 1
    ts_ms: int = Field(ge=0)
    mode: ModeId
    source: TelemetrySourceType
    rssi: int = Field(ge=-127, le=0)
    payload: dict[str, Any] = Field(default_factory=dict)


class HudState(BaseModel):
    """Shared state synchronized across /hud and /remote via WebSocket."""

    active_mode: ModeId = "01"
    source: TelemetrySourceType = "simulator"
    paused: bool = False
    intensity: float = Field(default=0.75, ge=0.0, le=1.0)
    frame_seq: int = 0
    telemetry: TelemetryFrame | None = None


class WsCommand(BaseModel):
    """Command frame sent from /hud or /remote to the backend hub."""

    action: CommandAction
    mode: ModeId | None = None
    intensity: float | None = Field(default=None, ge=0.0, le=1.0)


def parse_ndjson_line(raw_line: str) -> TelemetryFrame:
    """Parse and validate one NDJSON telemetry line from simulator or ESP32 UART."""
    cleaned = raw_line.strip()
    if not cleaned:
        raise ValueError("Empty telemetry line")
    return TelemetryFrame.model_validate_json(cleaned)
