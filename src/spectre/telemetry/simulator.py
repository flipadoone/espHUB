from __future__ import annotations

import asyncio
import math
import time
from typing import AsyncIterator

from spectre.schemas import ModeId, TelemetryFrame
from spectre.telemetry.base import TelemetrySource


class SimulatorTelemetrySource(TelemetrySource):
    """Generates deterministic 2.4 GHz RF and Honeypot telemetry frames when ESP32 is offline."""

    def __init__(self, tick_hz: float = 12.0) -> None:
        self._interval = 1.0 / max(1.0, tick_hz)
        self._mode: ModeId = "01"
        self._step = 0
        self._start = time.monotonic()

    @property
    def source_name(self) -> str:
        return "simulator"

    def set_mode(self, mode: ModeId) -> None:
        self._mode = mode if mode in ("01", "02") else "01"

    def reset(self) -> None:
        self._step = 0
        self._start = time.monotonic()

    def build_frame(self) -> TelemetryFrame:
        self._step += 1
        t = self._step * 0.25
        ts_ms = int((time.monotonic() - self._start) * 1000)
        rssi = int(-58 + math.sin(t) * 14)
        payload = self._build_payload(t, rssi)
        return TelemetryFrame(v=1, ts_ms=ts_ms, mode=self._mode, source="simulator", rssi=rssi, payload=payload)

    def _build_payload(self, t: float, rssi: int) -> dict:
        if self._mode == "01":
            twin = (self._step // 25) % 2 == 1
            nets = [
                {"ssid": "Spectre_Lab_2G", "bssid": "AA:11:22:33:44:01", "ch": 6, "rssi": -49, "enc": "WPA2", "evil_twin_flag": False},
                {"ssid": "Vizinho_Fibra", "bssid": "BB:22:33:44:55:02", "ch": 1, "rssi": -71, "enc": "WPA2", "evil_twin_flag": False},
                {"ssid": "Cafe_Livre", "bssid": "CC:33:44:55:66:03", "ch": 11, "rssi": -66, "enc": "OPEN", "evil_twin_flag": twin},
            ]
            if twin:
                nets.append(
                    {"ssid": "Cafe_Livre", "bssid": "DE:AD:BE:EF:00:99", "ch": 11, "rssi": -43, "enc": "OPEN", "evil_twin_flag": True}
                )
            devices = [
                {"mac_masked": "A4:83:E7:**:**:19", "rssi": int(-52 + math.sin(t) * 4), "channel": 6, "type": "client"},
                {"mac_masked": "3C:22:FB:**:**:8A", "rssi": int(-68 + math.cos(t) * 5), "channel": 1, "type": "client"},
            ]
            return {"networks": nets, "devices": devices}

        return {
            "probes": [
                {"client_mac_masked": "A4:83:E7:**:**:19", "ssid_target": "Casa_5G_Backup", "hits": 4 + (self._step // 10)},
                {"client_mac_masked": "3C:22:FB:**:**:8A", "ssid_target": "SENAC_WIFI", "hits": 2 + (self._step // 15)},
                {"client_mac_masked": "98:FA:9B:**:**:4C", "ssid_target": "<wildcard>", "hits": 9 + (self._step // 6)},
            ]
        }

    async def frames(self) -> AsyncIterator[TelemetryFrame]:
        while True:
            yield self.build_frame()
            await asyncio.sleep(self._interval)
