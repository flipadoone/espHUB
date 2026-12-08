"""End-to-end WebSocket sync test between /hud and /remote clients."""

from fastapi.testclient import TestClient

from spectre.config import Settings
from spectre.main import create_app


def _wait_for_mode(ws, expected_mode: str) -> dict:
    while True:
        msg = ws.receive_json()
        if msg["type"] == "state" and msg["data"]["active_mode"] == expected_mode:
            return msg


def test_hud_and_remote_synchronize_mode_and_pause() -> None:
    app = create_app(Settings(spectre_pin="7788"))
    with TestClient(app) as client:
        with client.websocket_connect("/ws?role=hud") as hud_ws:
            with client.websocket_connect("/ws?role=remote&pin=7788") as remote_ws:
                assert hud_ws.receive_json()["type"] == "state"
                assert remote_ws.receive_json()["type"] == "state"

                remote_ws.send_json({"action": "set_mode", "mode": "04"})
                hud_state = _wait_for_mode(hud_ws, "04")
                remote_state = _wait_for_mode(remote_ws, "04")
                assert hud_state["data"]["active_mode"] == "04"
                assert remote_state["data"]["active_mode"] == "04"

                hud_ws.send_json({"action": "set_mode", "mode": "05"})
                assert _wait_for_mode(remote_ws, "05")["data"]["active_mode"] == "05"
