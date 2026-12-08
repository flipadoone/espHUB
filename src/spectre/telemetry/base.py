"""TelemetrySource protocol and Spec 002 ESP32 serial contract."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol

from spectre.schemas import ModeId, TelemetryFrame, TelemetrySourceType, parse_ndjson_line


@dataclass(frozen=True, slots=True)
class SerialContractConfig:
    """UART0 CH340 connection parameters for ESP32-S v1.3 (Spec 002)."""

    port: str = "/dev/ttyUSB0"
    baudrate: int = 115200
    newline: str = "\n"

    @staticmethod
    def decode_line(raw_line: str) -> TelemetryFrame:
        """Decode one NDJSON line received from ESP32 UART0."""
        return parse_ndjson_line(raw_line)


class TelemetrySource(Protocol):
    """Unified source interface implemented by simulator and serial driver."""

    source_name: TelemetrySourceType

    async def start(self) -> None:
        """Initialize the telemetry source."""

    async def stop(self) -> None:
        """Release resources cleanly."""

    def set_mode(self, mode: ModeId) -> None:
        """Update active telemetry mode (01..02)."""

    def set_channel(self, channel: int | None) -> None:
        """Lock Wi-Fi channel (1..13) or 0/None for auto-hop."""

    def set_intensity(self, intensity: float) -> None:
        """Adjust gain/sensitivity factor (0.0..1.0)."""

    def frames(self) -> AsyncIterator[TelemetryFrame]:
        """Yield TelemetryFrame items continuously while active."""
