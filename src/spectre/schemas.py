from __future__ import annotations

import json
from typing import Any, Literal
from pydantic import BaseModel, Field

ModeId = Literal["01", "02"]
SourceId = Literal["serial", "simulator"]
TelemetrySourceType = SourceId

MODE_LABELS: dict[str, str] = {
    "01": "Radar RF / Evil Twin",
    "02": "Honeypot Lab",
}


class TelemetryFrame(BaseModel):
    v: int = 1
    ts_ms: int = Field(default=0, ge=0)
    mode: ModeId = "01"
    channel: int = 0
    source: SourceId = "simulator"
    rssi: int = Field(default=-95, ge=-127, le=0)
    payload: dict[str, Any] = Field(default_factory=dict)


class HudState(BaseModel):
    active_mode: ModeId = "01"
    mode: ModeId = "01"
    channel: int = 0
    paused: bool = False
    source: SourceId = "simulator"
    clients: int = 0
    connected_clients: int = 0
    frame_seq: int = 0
    last_error: str | None = None
    telemetry: TelemetryFrame | None = None
    last_frame: TelemetryFrame | None = None


class WsCommand(BaseModel):
    action: Literal["set_mode", "set_channel", "toggle_pause", "reset"]
    mode: ModeId | None = None
    channel: int | None = Field(default=None, ge=1, le=13)


def _normalize_networks(raw_nets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ssid_bssids: dict[str, set[str]] = {}
    for item in raw_nets:
        ssid = str(item.get("ssid", "<hidden>"))
        bssid = str(item.get("bssid", "00:00:00:00:00:00"))
        ssid_bssids.setdefault(ssid, set()).add(bssid)

    normalized: list[dict[str, Any]] = []
    for item in raw_nets:
        ssid = str(item.get("ssid", "<hidden>"))
        bssid = str(item.get("bssid", "00:00:00:00:00:00"))
        normalized.append({
            "ssid": ssid,
            "bssid": bssid,
            "ch": int(item.get("ch", item.get("channel", 1))),
            "rssi": int(item.get("rssi", -95)),
            "enc": str(item.get("enc", "OPEN")),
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

    raw_mode = str(data.get("mode", fallback_mode))
    if raw_mode not in ("01", "02"):
        raise ValueError(f"Unsupported mode: {raw_mode}")
    mode: ModeId = raw_mode
    rssi = max(-127, min(0, int(data.get("rssi", -95))))
    noise_floor = int(data.get("noise_floor", -95))
    pert = max(0.0, min(1.0, float(data.get("perturbation", 0.0))))
    ch = int(data.get("channel", 1))
    nets = _normalize_networks(list(data.get("networks", [])))
    probes = _normalize_probes(list(data.get("probes", [])))
    devices = list(data.get("devices", []))

    payload: dict[str, Any] = {
        "noise_floor": noise_floor,
        "perturbation": pert,
        "channel": ch,
        "networks": nets,
        "probes": probes,
        "devices": devices,
        "scenario": "ESP32_REAL",
        "events": [
            f"CH:{ch} RSSI:{rssi}dBm NF:{noise_floor}dBm",
            f"NETS:{len(nets)} DEVS:{len(devices)} PROBES:{len(probes)}",
        ],
    }
    return TelemetryFrame(
        v=1,
        ts_ms=max(0, int(data.get("ts_ms", 0))),
        mode=mode,
        source="serial",
        rssi=rssi,
        payload=payload,
    )


parse_ndjson_line = parse_serial_telemetry
