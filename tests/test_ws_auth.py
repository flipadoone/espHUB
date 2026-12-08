"""Tests for PIN authentication and WebSocket command flow."""

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from spectre.config import Settings
from spectre.main import create_app


def _make_client(pin: str = "4242") -> TestClient:
    app = create_app(Settings(spectre_pin=pin))
    return TestClient(app)


def test_post_auth_validates_pin_and_rejects_unset() -> None:
    with _make_client("") as unset_client:
        assert unset_client.post("/api/auth", json={"pin": ""}).status_code == 401
        assert unset_client.post("/api/auth", json={"pin": "1234"}).status_code == 401

    with _make_client("9876") as client:
        assert client.post("/api/auth", json={"pin": "0000"}).status_code == 401
        resp = client.post("/api/auth", json={"pin": "9876"})
        assert resp.status_code == 200
        assert resp.json() == {"authenticated": True}


def test_ws_remote_rejects_invalid_pin_with_4001() -> None:
    with _make_client("4242") as client:
        with pytest.raises(WebSocketDisconnect) as exc_info:
            with client.websocket_connect("/ws?role=remote&pin=wrong"):
                pass
        assert exc_info.value.code == 4001


def test_ws_remote_accepts_valid_pin_and_switches_mode() -> None:
    with _make_client("4242") as client:
        with client.websocket_connect("/ws?role=remote&pin=4242") as ws:
            initial = ws.receive_json()
            assert initial["type"] == "state"
            assert initial["data"]["active_mode"] == "01"

            ws.send_json({"action": "set_mode", "mode": "03"})
            while True:
                msg = ws.receive_json()
                if msg["type"] == "state" and msg["data"]["active_mode"] == "03":
                    break
            assert msg["data"]["active_mode"] == "03"

            while True:
                frame = ws.receive_json()
                if frame["type"] == "telemetry" and frame["data"]["mode"] == "03":
                    break
            assert frame["data"]["source"] == "simulator"
