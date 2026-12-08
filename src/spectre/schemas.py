"""Data schemas and NDJSON serial contract for Spectre HUD."""

from __future__ import annotations

import json
import math
from typing import Any, Literal

from pydantic import BaseModel, Field

ModeId = Literal["01", "02", "03", "04", "05"]
TelemetrySourceType = Literal["simulator", "serial"]
CommandAction = Literal["set_mode", "set_channel", "toggle_pause", "set_intensity", "reset", "ping"]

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
    channel: int = Field(default=0, ge=0, le=13)
    frame_seq: int = 0
    telemetry: TelemetryFrame | None = None


class WsCommand(BaseModel):
    """Command frame sent from /hud or /remote to the backend hub."""

    action: CommandAction
    mode: ModeId | None = None
    channel: int | None = Field(default=None, ge=0, le=13)
    intensity: float | None = Field(default=None, ge=0.0, le=1.0)


def parse_ndjson_line(raw_line: str) -> TelemetryFrame:
    """Parse and validate one NDJSON telemetry line from simulator or ESP32 UART."""
    cleaned = raw_line.strip()
    if not cleaned:
        raise ValueError("Empty telemetry line")
    return TelemetryFrame.model_validate_json(cleaned)


def _normalize_networks(raw_nets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ssid_bssids: dict[str, set[str]] = {}
    for item in raw_nets:
        ssid = str(item.get("ssid", ""))
        if ssid:
            ssid_bssids.setdefault(ssid, set()).add(str(item.get("bssid", "")))
    normalized: list[dict[str, Any]] = []
    for item in raw_nets:
        ssid = str(item.get("ssid", ""))
        normalized.append({
            "ssid": ssid or "<hidden>",
            "bssid": str(item.get("bssid", "00:00:00:00:00:00")),
            "ch": int(item.get("ch", item.get("channel", 1))),
            "rssi": int(item.get("rssi", -90)),
            "evil_twin_flag": bool(item.get("evil_twin_flag", len(ssid_bssids.get(ssid, ())) > 1)),
        })
    return normalized


def _normalize_probes(raw_probes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{
        "client_mac_masked": str(p.get("client_mac_masked", p.get("mac", "00:00:00:**:**:00"))),
        "ssid_target": str(p.get("ssid_target", p.get("ssid", "<wildcard>"))),
        "hits": int(p.get("hits", 1)),
    } for p in raw_probes]


def parse_serial_telemetry(raw_line: str, fallback_mode: ModeId = "01") -> TelemetryFrame:
    """Parse flat ESP32-S JSON telemetry or nested Spec 001 frames into TelemetryFrame."""
    cleaned = raw_line.strip()
    if not cleaned:
        raise ValueError("Empty serial telemetry line")
    data = json.loads(cleaned)
    if isinstance(data, dict) and isinstance(data.get("payload"), dict):
        return TelemetryFrame.model_validate(data)
    if not isinstance(data, dict):
        raise ValueError("Serial line must be a JSON object")

    mode: ModeId = data.get("mode", fallback_mode)
    rssi = max(-127, min(0, int(data.get("rssi", -95))))
    noise_floor = int(data.get("noise_floor", -95))
    pert = max(0.0, min(1.0, float(data.get("perturbation", 0.0))))
    ch = int(data.get("channel", 1))
    nets = _normalize_networks(list(data.get("networks", [])))
    probes = _normalize_probes(list(data.get("probes", [])))
    devices = list(data.get("devices", []))

    amps = [round(max(0.05, min(1.0, pert * (0.65 + 0.35 * math.sin(i * 0.8 + ch)))), 3) for i in range(8)]
    wave = [round(math.sin(i * 0.55) * max(0.15, pert), 3) for i in range(16)]
    payload: dict[str, Any] = {
        "noise_floor": noise_floor, "perturbation": pert, "channel": ch,
        "csi_amp": amps, "phase_delta": round((rssi + 95) / 30.0, 3),
        "motion": round(pert, 3), "zone": "MOVIMENTO" if pert > 0.35 else "ESTAVEL",
        "networks": nets, "probes": probes, "devices": devices,
        "freq_hz": int(220 + pert * 880), "amp": round(max(0.15, pert), 2),
        "prox_cm": round(max(4.0, 45.0 * (1.0 - pert)), 1), "waveform": wave,
        "scenario": "ESP32_REAL", "sim_load": round(pert, 2),
        "events": [f"CH:{ch} RSSI:{rssi}dBm NF:{noise_floor}dBm", f"NETS:{len(nets)} PROBES:{len(probes)}"],
    }
    return TelemetryFrame(
        v=1, ts_ms=max(0, int(data.get("ts_ms", 0))), mode=mode,
        source="serial", rssi=rssi, payload=payload,
    )
