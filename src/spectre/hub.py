"""WebSocket hub and shared state manager for Spectre HUD."""

from __future__ import annotations

import asyncio
import contextlib
from typing import Any

from fastapi import WebSocket

from spectre.config import Settings
from spectre.schemas import HudState
from spectre.telemetry.base import TelemetrySource


class HudHub:
    """Manages /hud and /remote WebSocket clients and shared HUD state."""

    def __init__(self, settings: Settings, source: TelemetrySource) -> None:
        self.settings = settings
        self.source = source
        self.state = HudState(source=source.source_name)
        self._clients: set[WebSocket] = set()
        self._task: asyncio.Task[None] | None = None

    def authorize_ws(self, role: str, pin: str | None) -> bool:
        """Allow /hud projector view directly; enforce SPECTRE_PIN on remote."""
        if role == "hud":
            return True
        return self.settings.verify_pin(pin)

    async def connect(self, ws: WebSocket, role: str, pin: str | None) -> bool:
        """Accept authorized WebSocket or reject with code 4001."""
        if not self.authorize_ws(role, pin):
            await ws.close(code=4001)
            return False
        await ws.accept()
        self._clients.add(ws)
        await ws.send_json(self.snapshot_message())
        return True

    def disconnect(self, ws: WebSocket) -> None:
        """Remove disconnected WebSocket client."""
        self._clients.discard(ws)

    def snapshot_message(self) -> dict[str, Any]:
        """Serialize current state snapshot for WebSocket broadcast."""
        return {"type": "state", "data": self.state.model_dump()}

    async def _broadcast(self, message: dict[str, Any]) -> None:
        """Send JSON payload to all active clients, pruning dead sockets."""
        stale: list[WebSocket] = []
        for ws in list(self._clients):
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self._clients.discard(ws)
