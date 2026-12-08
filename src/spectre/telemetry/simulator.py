"""Deterministic/synthetic telemetry simulator for Spectre HUD Spec 001."""

from __future__ import annotations

import asyncio
import math
import time
from collections.abc import AsyncIterator
from typing import Any

from spectre.schemas import ModeId, TelemetryFrame, TelemetrySourceType


class SimulatorTelemetrySource:
    """Emits TelemetryFrame packets at ~10 Hz using the Spec 001/002 contract."""

    source_name: TelemetrySourceType = "simulator"

    def __init__(self, interval_s: float = 0.1) -> None:
        self._interval_s = interval_s
        self._mode: ModeId = "01"
        self._channel: int = 0
        self._intensity: float = 0.75
        self._running = False
        self._step = 0

    async def start(self) -> None:
        self._running = True

    async def stop(self) -> None:
        self._running = False

    def set_mode(self, mode: ModeId) -> None:
        self._mode = mode

    def set_channel(self, channel: int | None) -> None:
        self._channel = 0 if not channel else max(1, min(13, int(channel)))

    def set_intensity(self, intensity: float) -> None:
        self._intensity = max(0.0, min(1.0, intensity))

    def build_frame(self) -> TelemetryFrame:
        """Build a single TelemetryFrame for the current active mode."""
        t = self._step * 0.25
        gain = 0.3 + 0.7 * self._intensity
        rssi = max(-95, min(-28, int(-58 + 16 * math.sin(t) * gain)))
        payload = self._payload_for_mode(t, gain)
        self._step += 1
        return TelemetryFrame(
            v=1, ts_ms=int(time.time() * 1000), mode=self._mode,
            source=self.source_name, rssi=rssi, payload=payload,
        )

    def _payload_for_mode(self, t: float, gain: float) -> dict[str, Any]:
        if self._mode == "01":
            amps = [round(abs(math.sin(t + i * 0.45)) * gain, 3) for i in range(8)]
            motion = round(min(1.0, (sum(amps) / len(amps)) * 1.35), 3)
            return {"csi_amp": amps, "phase_delta": round(math.cos(t) * 1.4, 3),
                    "motion": motion, "zone": "CORRIDOR_A" if motion > 0.45 else "IDLE"}
        if self._mode == "02":
            return {"networks": [
                {"ssid": "Spectre_Lab_5G", "bssid": "02:11:22:**:**:01", "ch": 6, "rssi": -46, "evil_twin_flag": False},
                {"ssid": "Free_Hotspot_AP", "bssid": "DE:AD:BE:**:**:99", "ch": 11, "rssi": int(-54 + 6 * math.sin(t)), "evil_twin_flag": True},
                {"ssid": "iPhone_Uplink", "bssid": "4A:88:10:**:**:3C", "ch": 1, "rssi": -41, "evil_twin_flag": False},
            ]}
        if self._mode == "03":
            prox = round(max(4.0, 42.0 - 30.0 * abs(math.sin(t * 0.8)) * gain), 1)
            freq = int(220 + (45.0 - prox) * 18)
            wave = [round(math.sin(t * 2 + i * 0.5) * gain, 3) for i in range(16)]
            return {"freq_hz": freq, "amp": round(gain, 2), "prox_cm": prox, "waveform": wave}
        if self._mode == "04":
            return {"probes": [
                {"client_mac_masked": "AA:BB:CC:**:**:1F", "ssid_target": "Corp_Guest", "hits": 3 + (self._step % 7)},
                {"client_mac_masked": "7C:10:9A:**:**:84", "ssid_target": "Airport_Free", "hits": 1 + (self._step % 5)},
            ]}
        return {"scenario": "SANDBOX_OFFLINE", "noise_floor": -91,
                "sim_load": round(0.35 + 0.4 * abs(math.sin(t)), 2),
                "events": [f"SIM_TICK_{self._step:04d}", "UART0_STANDBY"]}

    async def frames(self) -> AsyncIterator[TelemetryFrame]:
        while self._running:
            yield self.build_frame()
            await asyncio.sleep(self._interval_s)
