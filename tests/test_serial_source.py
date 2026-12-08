"""Tests for ESP32-S serial payload parsing, commands, and USB disconnect fallback."""

import asyncio
import json

from serial import SerialException

from spectre.config import Settings
from spectre.main import create_app
from spectre.schemas import WsCommand, parse_serial_telemetry
from spectre.telemetry.serial_source import SerialTelemetrySource


def test_parse_serial_telemetry_normalizes_esp32_payload() -> None:
    line = json.dumps({
        "v": 1, "ts_ms": 5000, "mode": "02", "source": "serial",
        "rssi": -52, "noise_floor": -94, "perturbation": 0.61, "channel": 6,
        "networks": [
            {"ssid": "CorpWiFi", "bssid": "11:22:33:44:55:66", "rssi": -49, "channel": 6},
            {"ssid": "CorpWiFi", "bssid": "AA:BB:CC:DD:EE:FF", "rssi": -68, "channel": 11},
        ],
        "probes": [{"client_mac_masked": "AA:BB:CC:**:**:1F", "ssid": "Guest", "hits": 4}],
    })
    frame = parse_serial_telemetry(line)
    assert frame.source == "serial"
    assert frame.rssi == -52
    assert frame.payload["noise_floor"] == -94
    assert frame.payload["perturbation"] == 0.61
    assert frame.payload["networks"][0]["evil_twin_flag"] is True
    assert frame.payload["networks"][1]["ch"] == 11
    assert frame.payload["probes"][0]["ssid_target"] == "Guest"


def test_serial_source_commands_and_usb_disconnect_fallback() -> None:
    written: list[bytes] = []
    calls = {"open": 0}

    class FakeSerial:
        def __init__(self, *_args, **_kwargs) -> None:
            calls["open"] += 1
            self.step = 0

        def write(self, data: bytes) -> int:
            written.append(data)
            return len(data)

        def readline(self) -> bytes:
            self.step += 1
            if calls["open"] == 1 and self.step == 1:
                return (json.dumps({"rssi": -50, "noise_floor": -93, "perturbation": 0.4}) + "\n").encode()
            if calls["open"] == 1 and self.step == 2:
                raise SerialException("USB cable unplugged")
            return (json.dumps({"rssi": -44, "noise_floor": -91, "perturbation": 0.8}) + "\n").encode()

        def close(self) -> None:
            pass

    async def run() -> list:
        src = SerialTelemetrySource(reconnect_interval_s=0.01, serial_factory=FakeSerial)
        await src.start()
        src.set_mode("02")
        src.set_channel(6)
        out = []
        async for frame in src.frames():
            out.append(frame)
            if len(out) == 3:
                break
        await src.stop()
        return out

    frames = asyncio.run(run())
    assert b"MODE:2\n" in written
    assert b"CH:6\n" in written
    assert frames[0].rssi == -50
    assert frames[1].payload.get("serial_connected") is False
    assert frames[2].rssi == -44


def test_create_app_uses_serial_source_and_forwards_commands() -> None:
    app = create_app(Settings(spectre_pin="1234", telemetry_source="serial"))
    hub = app.state.hub
    assert isinstance(hub.source, SerialTelemetrySource)
    asyncio.run(hub.apply_command(WsCommand(action="set_mode", mode="04")))
    asyncio.run(hub.apply_command(WsCommand(action="set_channel", channel=11)))
    assert hub.state.active_mode == "04"
    assert hub.state.channel == 11
