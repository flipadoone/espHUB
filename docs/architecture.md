# Arquitetura do Projeto — Spectre HUD

## 1. Visão Geral e Rede
O **Spectre HUD** opera localmente na LAN / Hotspot do iPhone em `0.0.0.0:8000` (**zero Bluetooth**), com autenticação por PIN (`SPECTRE_PIN` via `.env`).

## 2. Stack Tecnológica
- **Backend:** Python (`FastAPI`, `Uvicorn`, `Pydantic`, `pyserial`), servindo API REST, WebSocket (`/ws`) e arquivos estáticos.
- **Firmware (`firmware/`):** Arduino/PlatformIO para `nodemcu-32s` (`esp_wifi.h` em modo promíscuo, LED `GPIO 2`, comandos `MODE:1..5` e `CH:1..13` via `UART0` a `115200` baud).
- **Frontend `/hud`:** HTML5 + CSS + Vanilla JS/Canvas em tela cheia (16:9) otimizado para projetor HY300 (paleta verde `#00FF88`, roxo `#A855F7`, cinza `#12151B`), com Menu Radial via PS4 Gamepad API (USB) e teclado.
- **Frontend `/remote`:** Painel touch responsivo para Safari/iOS sincronizado em tempo real via WebSocket.

## 3. Fluxo de Dados e Contrato Serial (Spec 001 -> Spec 002)
```text
[TelemetrySource] ──(NDJSON frame)──▶ [HudHub / Estado] ──(WS /ws)──▶ /hud & /remote
   ├─ Spec 001: SimulatorTelemetrySource (simulador interno)
   └─ Spec 002: SerialTelemetrySource (/dev/ttyUSB0, 115200 baud, ESP32-S v1.3)
```

- **Placa oficial (M002):** ESP32-S CH340 38-pin v1.3 (`nodemcu-32s`), `UART0` (`GPIO1`/`GPIO3`).
- **Modos do Sistema:** `[01]` Sonar Wallhack (CSI), `[02]` Radar RF / Evil Twin, `[03]` Teremin Visual, `[04]` Honeypot Lab, `[05]` Simulador Offline.
