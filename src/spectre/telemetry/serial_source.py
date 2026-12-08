"""Async pyserial TelemetrySource for ESP32-S v1.3 (/dev/ttyUSB0 @ 115200)."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import threading
import time
from collections.abc import AsyncIterator, Callable
from typing import Any

from pydantic import ValidationError
import serial
from serial import SerialException

from spectre.schemas import ModeId, TelemetryFrame, TelemetrySourceType, parse_serial_telemetry

logger = logging.getLogger(__name__)


class SerialTelemetrySource:
    """Reads NDJSON frames and dispatches MODE/CH commands over UART0 with USB reconnect."""

    source_name: TelemetrySourceType = "serial"

    def __init__(
        self,
        port: str = "/dev/ttyUSB0",
        baudrate: int = 115200,
        reconnect_interval_s: float = 1.5,
        serial_factory: Callable[..., Any] | None = None,
    ) -> None:
        self.port = port
        self.baudrate = baudrate
        self.reconnect_interval_s = reconnect_interval_s
        self._serial_factory = serial_factory or serial.Serial
        self._mode: ModeId = "01"
        self._channel: int = 0
        self._intensity: float = 0.75
        self._running = False
        self._ser: Any | None = None
        self._lock = threading.Lock()

    async def start(self) -> None:
        self._running = True

    async def stop(self) -> None:
        self._running = False
        await asyncio.to_thread(self._close_serial)

    def set_mode(self, mode: ModeId) -> None:
        self._mode = mode
        self._write_command(f"MODE:{int(mode)}\n")

    def set_channel(self, channel: int | None) -> None:
        self._channel = 0 if not channel else max(1, min(13, int(channel)))
        cmd = "CH:AUTO\n" if self._channel == 0 else f"CH:{self._channel}\n"
        self._write_command(cmd)

    def set_intensity(self, intensity: float) -> None:
        self._intensity = max(0.0, min(1.0, intensity))

    def _open_serial(self) -> bool:
        with self._lock:
            if self._ser is not None:
                return True
            try:
                self._ser = self._serial_factory(self.port, self.baudrate, timeout=0.25)
                self._send_locked(f"MODE:{int(self._mode)}\n")
                if self._channel > 0:
                    self._send_locked(f"CH:{self._channel}\n")
                return True
            except (SerialException, OSError) as exc:
                logger.warning("Serial %s unavailable (%s); retrying", self.port, exc)
                self._ser = None
                return False

    def _close_serial(self) -> None:
        with self._lock:
            if self._ser is not None:
                with contextlib.suppress(Exception):
                    self._ser.close()
                self._ser = None

    def _send_locked(self, text: str) -> None:
        if self._ser is None:
            return
        try:
            self._ser.write(text.encode("ascii"))
        except (SerialException, OSError):
            with contextlib.suppress(Exception):
                self._ser.close()
            self._ser = None

    def _write_command(self, text: str) -> None:
        with self._lock:
            self._send_locked(text)

    def _read_line_blocking(self) -> str:
        with self._lock:
            ser = self._ser
        if ser is None:
            raise SerialException("Port closed")
        raw = ser.readline()
        return raw.decode("utf-8", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)

    def _fallback_frame(self) -> TelemetryFrame:
        frame = parse_serial_telemetry(json.dumps({
            "v": 1, "ts_ms": int(time.time() * 1000), "mode": self._mode,
            "rssi": -95, "noise_floor": -95, "perturbation": 0.0,
            "channel": self._channel or 1, "networks": [], "probes": [],
        }), fallback_mode=self._mode)
        frame.payload["serial_connected"] = False
        frame.payload["events"] = [f"USB_RETRYING:{self.port}"]
        return frame

    async def frames(self) -> AsyncIterator[TelemetryFrame]:
        while self._running:
            if self._ser is None and not await asyncio.to_thread(self._open_serial):
                yield self._fallback_frame()
                await asyncio.sleep(self.reconnect_interval_s)
                continue
            try:
                line = await asyncio.to_thread(self._read_line_blocking)
            except (SerialException, OSError) as exc:
                logger.warning("Serial %s disconnected (%s); falling back", self.port, exc)
                await asyncio.to_thread(self._close_serial)
                yield self._fallback_frame()
                await asyncio.sleep(self.reconnect_interval_s)
                continue
            if not line.strip():
                continue
            try:
                yield parse_serial_telemetry(line, fallback_mode=self._mode)
            except (ValueError, ValidationError, json.JSONDecodeError):
                continue
