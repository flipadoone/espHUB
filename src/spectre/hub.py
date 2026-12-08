"""WebSocket hub and shared state manager for Spectre HUD."""

from __future__ import annotations

import asyncio
import contextlib
from typing import Any

from fastapi import WebSocket

from spectre.config import Settings
from spectre.schemas import HudState, WsCommand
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

    async def start(self) -> None:
        """Start telemetry source and background broadcast task."""
        await self.source.start()
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._pump_telemetry())

    async def stop(self) -> None:
        """Stop background task and release telemetry source."""
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        await self.source.stop()

    async def apply_command(self, cmd: WsCommand) -> None:
        """Mutate shared HUD state from a validated command and broadcast."""
        if cmd.action == "ping":
            return
        if cmd.action == "set_mode" and cmd.mode is not None:
            self.state.active_mode = cmd.mode
            self.source.set_mode(cmd.mode)
        elif cmd.action == "set_channel":
            self.state.channel = 0 if not cmd.channel else cmd.channel
            self.source.set_channel(cmd.channel)
        elif cmd.action == "toggle_pause":
            self.state.paused = not self.state.paused
        elif cmd.action == "set_intensity" and cmd.intensity is not None:
            self.state.intensity = cmd.intensity
            self.source.set_intensity(cmd.intensity)
        elif cmd.action == "reset":
            self.state.paused = False
            self.state.intensity = 0.75
            self.state.channel = 0
            self.state.frame_seq = 0
            self.source.set_intensity(0.75)
            self.source.set_channel(0)
        await self._broadcast(self.snapshot_message())

    async def _pump_telemetry(self) -> None:
        """Stream frames from TelemetrySource to all connected clients."""
        async for frame in self.source.frames():
            if self.state.paused:
                continue
            self.state.frame_seq += 1
            self.state.telemetry = frame
            await self._broadcast({"type": "telemetry", "seq": self.state.frame_seq,
                                   "data": frame.model_dump()})
