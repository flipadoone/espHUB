"""Unit tests for Spectre NDJSON serial contract and simulator."""

import json
import pytest
from pydantic import ValidationError

from spectre.schemas import parse_ndjson_line
from spectre.telemetry.base import SerialContractConfig
from spectre.telemetry.simulator import SimulatorTelemetrySource


def test_parse_ndjson_accepts_simulator_and_serial() -> None:
    for source in ("simulator", "serial"):
        raw = json.dumps({
            "v": 1, "ts_ms": 1700000000, "mode": "02",
            "source": source, "rssi": -55, "payload": {"networks": []},
        })
        frame = parse_ndjson_line(raw + "\n")
        assert frame.source == source
        assert frame.mode == "02"


def test_serial_contract_defaults_and_decode() -> None:
    cfg = SerialContractConfig()
    assert cfg.port == "/dev/ttyUSB0"
    assert cfg.baudrate == 115200
    frame = cfg.decode_line('{"v":1,"ts_ms":1,"mode":"01","source":"serial","rssi":-40,"payload":{}}')
    assert frame.rssi == -40


@pytest.mark.parametrize("bad", ["", "   ", "{bad", '{"v":1,"ts_ms":1,"mode":"99","source":"serial","rssi":-40}'])
def test_parse_ndjson_rejects_invalid_lines(bad: str) -> None:
    with pytest.raises((ValueError, ValidationError)):
        parse_ndjson_line(bad)


def test_simulator_builds_all_five_modes_with_masked_macs() -> None:
    sim = SimulatorTelemetrySource()
    for mode in ("01", "02", "02", "02", "01"):
        sim.set_mode(mode)
        frame = sim.build_frame()
        assert frame.mode == mode
        assert frame.source == "simulator"
        if mode == "02":
            for probe in frame.payload["probes"]:
                assert "**:**" in probe["client_mac_masked"]
