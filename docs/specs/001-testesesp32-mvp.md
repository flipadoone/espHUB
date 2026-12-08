# Spec 001: Spectre HUD MVP (Simulador + Contrato Serial ESP32)

## 1. Problema e Objetivo
Construir o MVP do sistema **Spectre HUD**, uma estação visual de telemetria e experimentação RF/Wi-Fi em rede local (LAN / Hotspot do iPhone em `0.0.0.0:8000`, **sem Bluetooth**), composta por um backend Python (FastAPI + WebSocket) e duas interfaces web sincronizadas:
- `/hud`: projeção fullscreen para projetor HY300 com Menu Radial controlado por controle PS4 (via USB/Gamepad API no navegador) e teclado.
- `/remote`: painel touch responsivo para Safari/iOS protegido por PIN configurado no `.env`.

Nesta **Spec 001**, toda a telemetria é gerada por um simulador interno, porém utilizando exatamente o mesmo contrato de dados serial (JSON/NDJSON a `115200` baud em `/dev/ttyUSB0`) que a placa oficial **ESP32-S CH340 38-pin v1.3 (`nodemcu-32s`)** usará na **Spec 002**.

---

## 2. Requisitos Funcionais e Arquitetura

### 2.1 Backend, Rede e Segurança
- [ ] **Servidor LAN sem Bluetooth:** FastAPI + Uvicorn servindo em `0.0.0.0:8000` (configurável via `HOST` e `PORT` no `.env`), sem qualquer dependência de BLE ou Bluetooth clássico.
- [ ] **Autenticação por PIN:** Todas as ações de controle e conexões `/remote` exigem validação contra `SPECTRE_PIN` lido de variável de ambiente (`os.getenv`), com comparação segura (`hmac.compare_digest`).
- [ ] **Estado e Sincronização WebSocket (`/ws`):** Broadcast bidirecional em tempo real entre `/hud` e `/remote` mantendo o estado compartilhado (`active_mode`, `source`, `paused`, `intensity`, `frame_seq`, `telemetry`).

### 2.2 Contrato Serial e Abstração de Telemetria (Pronto para Spec 002)
- [ ] **Interface `TelemetrySource`:** Abstração única com métodos `start()`, `stop()` e `frames() -> AsyncIterator[TelemetryFrame]`.
  - Spec 001 implementa `SimulatorTelemetrySource` (gera frames compatíveis a ~10–20 Hz para o modo ativo).
  - Spec 002 plugará `SerialTelemetrySource` lendo `/dev/ttyUSB0` a `115200` baud (`UART0` GPIO1/GPIO3) via `TELEMETRY_SOURCE=serial`.
- [ ] **Contrato NDJSON (1 linha JSON por frame):**
  ```json
  {
    "v": 1,
    "ts_ms": 1700000000,
    "mode": "01",
    "source": "simulator",
    "rssi": -54,
    "payload": { "csi_amp": [0.12, 0.85, 0.41], "motion": 0.72 }
  }
  ```
- [ ] **Payloads por modo:**
  - `01` (`csi`): `csi_amp[]`, `phase_delta`, `motion` (0.0–1.0), `zone`.
  - `02` (`rf_radar`): `networks[]` (`ssid`, `bssid`, `ch`, `rssi`, `evil_twin_flag`).
  - `03` (`theremin`): `freq_hz`, `amp`, `prox_cm`, `waveform`.
  - `04` (`honeypot`): `probes[]` (`client_mac_masked`, `ssid_target`, `hits`).
  - `05` (`offline_sim`): `scenario`, `noise_floor`, `sim_load`, `events[]`.

### 2.3 Rota `/hud` (Projetor HY300)
- [ ] **Visual Fullscreen & Paleta:** 100vw x 100vh sem scrollbars, alto contraste em **verde (`#00FF88`), roxo (`#A855F7`) e cinza (`#12151B` / `#2A303C`)**.
- [ ] **Menu Radial (5 Modos):** Anel radial central acionado por PS4 (Gamepad API via USB no browser: analógico esquerdo/D-Pad + `X`/Cross para confirmar, `L1`/`Option` para alternar menu) e teclado (`1`–`5`, setas/WASD, `Space`/`Enter`, `Tab`).
  - `[01] Sonar Wallhack (CSI)`
  - `[02] Radar RF / Evil Twin`
  - `[03] Teremin Visual`
  - `[04] Honeypot Lab`
  - `[05] Simulador Offline`
- [ ] **Renderização em Tempo Real:** Canvas/HUD dedicado para cada um dos 5 modos consumindo os frames recebidos via `/ws` (sem frameworks pesados de build).

### 2.4 Rota `/remote` (Safari / iOS)
- [ ] **UX Mobile Touch:** Layout responsivo (`100dvh`, `touch-action: manipulation`, áreas de toque >= 48px), compatível com Safari no iPhone conectado ao mesmo hotspot/LAN.
- [ ] **Fluxo de Acesso:** Tela de PIN (persiste token/sessão curta em `sessionStorage`), seguida de seletor rápido dos 5 modos, controles de intensidade/pausa/reset e cartão de telemetria ao vivo sincronizado com `/hud`.

---

## 3. Plano de Commits Atômicos (Máx. 200 linhas cada — alvo <= 100 linhas)

> Regra rígida: cada commit abaixo deve manter `git diff --cached --numstat <= 200` linhas (adições + remoções). Caso qualquer etapa se aproxime ou ultrapasse 200 linhas, aplicar obrigatoriamente a skill `.agents/skills/dividir-commit/SKILL.md` e dividir o commit em dois.

- [ ] **Commit 1 — `docs: documentar arquitetura do Spectre HUD`**
  - Atualizar `docs/architecture.md` com stack (FastAPI, WS, Vanilla JS/Canvas), fluxo de dados e contrato de hardware ESP32-S v1.3 (~45 linhas).
- [ ] **Commit 2 — `chore: configurar dependencias e variaveis de ambiente`**
  - Criar `requirements.txt` (`fastapi`, `uvicorn[standard]`, `pydantic`, `pytest`, `httpx`) e atualizar `.env.example` com `HOST`, `PORT`, `SPECTRE_PIN`, `TELEMETRY_SOURCE`, `SERIAL_PORT`, `SERIAL_BAUD` (~25 linhas).
- [ ] **Commit 3 — `feat: criar configuracao via env do Spectre HUD (parte 1/2)`**
  - Criar `src/spectre/__init__.py` e `src/spectre/config.py` (leitura segura de `HOST`, `PORT`, `SPECTRE_PIN` e parâmetros seriais via `os.getenv`) (~55 linhas).
- [ ] **Commit 4 — `feat: criar modelos e parser do contrato serial NDJSON (parte 2/2)`**
  - Criar `src/spectre/schemas.py` (`TelemetryFrame`, `HudState`, `WsCommand` e parser NDJSON compatível com `simulator` e `serial`) (~80 linhas).
- [ ] **Commit 5 — `feat: definir protocolo TelemetrySource para simulador e serial (parte 1/2)`**
  - Criar `src/spectre/telemetry/__init__.py` e `src/spectre/telemetry/base.py` (protocolo `TelemetrySource` + contrato serial `/dev/ttyUSB0` a `115200` baud para Spec 002) (~60 linhas).
- [ ] **Commit 6 — `feat: implementar SimulatorTelemetrySource para modos 01 a 05 (parte 2/2)`**
  - Criar `src/spectre/telemetry/simulator.py` (gerador de telemetria simulada para `[01]`..`[05]`) (~90 linhas).
- [ ] **Commit 7 — `feat: implementar estado e validacao de PIN no hub WebSocket (parte 1/2)`**
  - Criar `src/spectre/hub.py` com `HudHub` (registro de conexões `/hud` e `/remote`, validação de `SPECTRE_PIN` com `hmac.compare_digest` e `HudState`) (~75 linhas).
- [ ] **Commit 8 — `feat: implementar broadcast de telemetria e comandos no hub (parte 2/2)`**
  - Completar `src/spectre/hub.py` com loop assíncrono de streaming do `TelemetrySource`, troca de modo e pausa/reset (~65 linhas).
- [ ] **Commit 9 — `feat: criar app FastAPI com lifespan e endpoints REST (parte 1/2)`**
  - Criar `src/spectre/main.py` com inicialização da app FastAPI, `lifespan` do hub, `GET /api/health` e `POST /api/auth` (~60 linhas).
- [ ] **Commit 10 — `feat: adicionar endpoint WS /ws e estaticos /hud e /remote (parte 2/2)`**
  - Completar `src/spectre/main.py` com rota `WS /ws` e serviço de arquivos estáticos para `/hud` e `/remote` (~60 linhas).
- [ ] **Commit 11 — `test: testar parsing do contrato serial e schemas (parte 1/2)`**
  - Criar `tests/test_schemas.py` validando frames `01`..`05`, fontes `simulator`/`serial` e rejeição de payloads inválidos (~70 linhas).
- [ ] **Commit 12 — `test: testar autenticacao por PIN e comandos WebSocket (parte 2/2)`**
  - Criar `tests/test_ws_auth.py` cobrindo bloqueio de PIN inválido (`401` / WS `4001`), troca de modo e streaming simulado (~75 linhas).
- [ ] **Commit 13 — `feat: criar estrutura HTML do /hud fullscreen para HY300 (parte 1/2)`**
  - Criar `src/spectre/static/hud/index.html` com canvas principal, overlay do Menu Radial e barra de status (~60 linhas).
- [ ] **Commit 14 — `feat: aplicar tema verde, roxo e cinza do /hud (parte 2/2)`**
  - Criar `src/spectre/static/hud/hud.css` com viewport `100vw x 100vh` sem scrollbars e paleta `#00FF88` / `#A855F7` / `#12151B` (~80 linhas).
- [ ] **Commit 15 — `feat: implementar visualizacao do Menu Radial de 5 modos (parte 1/2)`**
  - Criar `src/spectre/static/hud/radial.js` (renderização radial dos modos `[01]`..`[05]`, abertura/fechamento e destaque de seleção) (~80 linhas).
- [ ] **Commit 16 — `feat: implementar controle PS4 Gamepad API e teclado no /hud (parte 2/2)`**
  - Criar `src/spectre/static/hud/input.js` (polling `navigator.getGamepads()` via USB + atalhos de teclado `1`–`5`, setas/WASD, `Space`/`Enter`, `Tab`) (~75 linhas).
- [ ] **Commit 17 — `feat: implementar renderizadores /hud dos modos 01 e 02 (parte 1/2)`**
  - Criar `src/spectre/static/hud/modes_rf.js` com Canvas para `[01] Sonar Wallhack (CSI)` e `[02] Radar RF / Evil Twin` (~90 linhas).
- [ ] **Commit 18 — `feat: implementar renderizadores /hud dos modos 03 a 05 (parte 2/2)`**
  - Criar `src/spectre/static/hud/modes_lab.js` com Canvas para `[03] Teremin Visual`, `[04] Honeypot Lab` e `[05] Simulador Offline` (~95 linhas).
- [ ] **Commit 19 — `feat: integrar cliente WebSocket e loop de renderizacao do /hud`**
  - Criar `src/spectre/static/hud/app.js` conectando `/ws`, despachando frames para os renderizadores e enviando seleção do Menu Radial (~75 linhas).
- [ ] **Commit 20 — `feat: criar layout touch /remote para Safari iOS (parte 1/2)`**
  - Criar `src/spectre/static/remote/index.html` e `src/spectre/static/remote/remote.css` (`100dvh`, `touch-action: manipulation`, botões `>= 48px`) (~95 linhas).
- [ ] **Commit 21 — `feat: implementar auth por PIN e sincronia WS no /remote (parte 2/2)`**
  - Criar `src/spectre/static/remote/remote.js` (validação de PIN via `/api/auth`, troca de modo e controles de pausa/intensidade via `/ws`) (~80 linhas).
- [ ] **Commit 22 — `test: adicionar smoke tests HTTP de /hud e /remote (parte 1/2)`**
  - Criar `tests/test_routes_http.py` validando resposta `200` de `/hud`, `/remote` e `/api/health` (~50 linhas).
- [ ] **Commit 23 — `test: validar sincronizacao WebSocket entre /hud e /remote (parte 2/2)`**
  - Criar `tests/test_ws_sync.py` validando sincronização bidirecional simultânea entre dois clientes WebSocket (~60 linhas).

---

## 4. Restrições e Segurança
- **Zero Bluetooth:** Proibido importar bibliotecas BLE/Bluetooth ou ativar interfaces Bluetooth no backend ou cliente.
- **Zero Hardcoding:** `SPECTRE_PIN` nunca pode ter valor padrão secreto no código-fonte; se ausente no ambiente, o servidor deve falhar ao iniciar ou bloquear autenticação remota explicitamente.
- **Privacidade no Modo 04 (Honeypot):** MACs simulados ou capturados devem trafegar mascarados nos payloads (`AA:BB:CC:**:**:FF`).
- **Isolamento do `.env`:** Garantir que `.env` permaneça no `.gitignore`, `.geminiignore` e `.cursorignore`; documentar todas as variáveis em `.env.example`.
- **Proteção de Hardware (referência M002):** Mesmo que o driver serial só entre na Spec 002, nenhum payload ou configuração pode assumir pinos `GPIO6..11` (Flash SPI) ou escrita em pinos `34, 35, 36, 39`.

---

## 5. Critérios de Aceite
1. **Dado** o servidor iniciado com `uvicorn spectre.main:app --host 0.0.0.0 --port 8000` e `SPECTRE_PIN` definido no `.env`, **quando** um navegador acessa `http://<IP-LAN>:8000/hud`, **então** a interface abre em fullscreen na paleta verde/roxo/cinza exibindo telemetria simulada ao vivo sem erros no console.
2. **Dado** o `/hud` aberto com controle PS4 conectado via USB ou teclado, **quando** o usuário aciona o Menu Radial e seleciona qualquer um dos modos `01` a `05`, **então** o modo ativo muda imediatamente no `/hud` e envia atualização via WebSocket.
3. **Dado** um iPhone no Safari acessando `http://<IP-LAN>:8000/remote`, **quando** o usuário informa o PIN incorreto, **então** o acesso e os comandos WebSocket são rejeitados (`401` / fechamento WS `4001`); **quando** informa o PIN do `.env`, **então** o painel desbloqueia e sincroniza bidirecionalmente com o `/hud`.
4. **Dado** um frame JSON válido seguindo o contrato NDJSON da Spec 001, **quando** validado pelo parser de `schemas.py`, **então** é aceito tanto com `source: "simulator"` (Spec 001) quanto com `source: "serial"` (Spec 002).
5. **Dado** qualquer commit da implementação desta Spec, **quando** executado `git diff --cached --numstat`, **então** nenhum commit excede 200 linhas alteradas e todos os testes em `tests/` passam.
