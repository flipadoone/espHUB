# espHUB — Spectre HUD & Wi-Fi Sensing Lab

Plataforma modular de telemetria RF, **Wi-Fi Sensing (CSI)** e visualização projetável em tempo real (**Videomapping / HUD**), construída com arquitetura **Spec-Driven Development (SDD)** para integração com **ESP32-S**.

---

## Visão Geral do Sistema

O projeto desacopla a captura de rádio frequência da renderização gráfica através de uma ponte WebSocket em Python:

1. **Sensor RF (`ESP32-S CH340 v1.3`):** Captura dados brutos de *Channel State Information* (CSI) e varredura promíscua 2.4 GHz via serial (`/dev/ttyUSB0`).
2. **Backend & Ponte (`Python / FastAPI`):** Processa telemetria (modo simulado na Spec 001 / serial na Spec 002), valida autenticação por PIN e sincroniza clientes via WebSocket (`/ws`).
3. **Interfaces Sincronizadas:**
   - **`/hud`:** Tela limpa em *fullscreen* para projeção em parede (projetor HY300), com **Menu Radial** controlado por controle PS4 (Gamepad API) ou teclado.
   - **`/remote`:** Painel responsivo *touch* otimizado para navegador mobile (Safari / iOS) via rede local ou Acesso Pessoal.

### Modos de Operação
- `[01]` **Sonar Wallhack (CSI):** Detecção de presença e perturbação de sinal através de paredes.
- `[02]` **Radar RF / Evil Twin:** Mapeamento de nós 2.4 GHz e monitoramento de anomalias.
- `[03]` **Teremin Visual:** Manipulação geométrica e shaders reativos por proximidade sem toque.
- `[04]` **Honeypot Lab:** Rede isca isolada para análise passiva de requisições em laboratório.
- `[05]` **Simulador Offline:** Gerador de telemetria sintética para calibração visual sem hardware plugado.

---

## Hardware Alvo

- **Placa:** ESP32-S CH340 38-pin v1.3 (`ESP-WROOM-32`, target `esp32` / `nodemcu-32s`)[cite: 5, 9]
- **Serial USB:** Conversor CH340 a `115200` baud (`UART0`: `GPIO1` TX / `GPIO3` RX)[cite: 5, 9]
- **Pinagem Crítica:**
  - `GPIO 2`: LED onboard (indicador de status/modo)[cite: 5]
  - `GPIO 0`: Botão `BOOT`[cite: 5]
  - `GPIO 6–11`: Reservados à Flash SPI interna (não utilizar)[cite: 9]
  - `GPIO 34, 35, 36, 39`: Somente entrada (*input-only*, sem pull-up interno)[cite: 5, 9]

---

## Estrutura do Repositório

```text
├── .agents/        # Regras de governança, skills e memória técnica (Urdume)
├── docs/           # Arquitetura e especificações aprovadas (docs/specs/)
├── scripts/        # Utilitários de automação e setup
├── src/spectre/    # Backend FastAPI, WebSocket e clientes /hud e /remote
└── tests/          # Testes automatizados (pytest)

teste de scaffold desenvolvido por mim, intitulado trem kit
