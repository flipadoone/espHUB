"""Environment configuration for Spectre HUD."""

from __future__ import annotations

import hmac
import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings loaded strictly from environment variables."""

    host: str = "0.0.0.0"
    port: int = 8000
    spectre_pin: str = ""
    telemetry_source: str = "simulator"
    serial_port: str = "/dev/ttyUSB0"
    serial_baud: int = 115200

    @property
    def pin_configured(self) -> bool:
        """Return True when a non-empty SPECTRE_PIN is configured."""
        return bool(self.spectre_pin)

    def verify_pin(self, candidate: str | None) -> bool:
        """Constant-time PIN comparison; rejects when PIN is unset."""
        if not self.spectre_pin or not candidate:
            return False
        return hmac.compare_digest(self.spectre_pin, candidate)


def load_settings() -> Settings:
    """Load runtime settings from process environment (and optional .env)."""
    if load_dotenv is not None:
        load_dotenv(override=False)
    return Settings(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        spectre_pin=os.getenv("SPECTRE_PIN", ""),
        telemetry_source=os.getenv("TELEMETRY_SOURCE", "simulator"),
        serial_port=os.getenv("SERIAL_PORT", "/dev/ttyUSB0"),
        serial_baud=int(os.getenv("SERIAL_BAUD", "115200")),
    )
