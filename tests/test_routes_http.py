"""HTTP smoke tests for /hud, /remote, and /api/health."""

from fastapi.testclient import TestClient

from spectre.config import Settings
from spectre.main import create_app


def test_http_routes_return_expected_pages() -> None:
    app = create_app(Settings(spectre_pin="7788"))
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["pin_configured"] is True

        hud = client.get("/hud/")
        assert hud.status_code == 200
        assert "Spectre HUD" in hud.text
        assert "radial-svg" in hud.text

        remote = client.get("/remote/")
        assert remote.status_code == 200
        assert "Spectre Remote" in remote.text
        assert "pin-form" in remote.text
