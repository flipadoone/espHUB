# Spec 002: Firmware ESP32-S v1.3 e Telemetria Serial Real

## 1. Problema e Objetivo
Substituir o simulador da Spec 001 por telemetria real capturada pela placa oficial **ESP32-S CH340 38-pin v1.3 (`nodemcu-32s`)** via `/dev/ttyUSB0` (`115200` baud, `UART0` GPIO1/GPIO3, conforme ficha **M002**), mantendo compatibilidade total com `/hud` e `/remote` sem alterar o protocolo WebSocket.

---

## 2. Requisitos Funcionais

### 2.1 Firmware ESP32-S (`firmware/src/main.cpp` + módulo Wi-Fi)
- [x] **Board e Framework:** PlatformIO `nodemcu-32s`, framework Arduino com `<esp_wifi.h>` e `<WiFi.h>`.
- [x] **Pinagem Segura (M002):** Usar apenas `GPIO 2` para o LED onboard (piscar em pacotes capturados e troca de modo) e `UART0` (`GPIO1`/`GPIO3` a `115200` baud); **proibido** usar `GPIO6..11` (Flash SPI) ou escrita em `GPIO34, 35, 36, 39`.
- [x] **Modo Promíscuo e Canais:** Ativar `esp_wifi_set_promiscuous(true)` alternando canais `1..13` automaticamente ou travando no canal alvo via comandos seriais `MODE:1`..`MODE:5`, `CH:1..13` e `CH:AUTO`.
- [x] **Contrato NDJSON (1 linha JSON por ciclo a 115200 baud):**
  - `rssi` (dBm real do último quadro/rede)
  - `noise_floor` (piso de ruído estimado)
  - `perturbation` (variação real de RSSI/densidade de pacotes em janela curta para modos `[01]` e `[03]`)
  - `networks[]` (`ssid`, `bssid`, `rssi`, `channel` para modo `[02]`)
  - `probes[]` (Probe Requests passivos com MAC mascarado nos 2 bytes centrais `AA:BB:CC:**:**:1F`, `ssid` sondado e `hits` para modo `[04]`).

### 2.2 Backend Python (`src/spectre/`)
- [x] **Dependência:** Adicionar `pyserial` ao `requirements.txt`.
- [x] **Leitor Serial Assíncrono:** Implementar `SerialTelemetrySource` ativado quando `TELEMETRY_SOURCE=serial` no `.env`, lendo `/dev/ttyUSB0` (`SERIAL_PORT`) a `115200` baud (`SERIAL_BAUD`).
- [x] **Bidirecionalidade `/ws` -> Serial:** Encaminhar comandos de troca de modo (`MODE:1`..`MODE:5`) e canal (`CH:1..13`) recebidos no WebSocket `/ws` diretamente para a serial da ESP32-S.
- [x] **Resiliência USB:** Caso o cabo USB desconecte momentaneamente (`SerialException`/`OSError`), manter o servidor ativo com reconexão automática e frames seguros de fallback.

---

## 3. Plano de Commits Atômicos (Máx. 200 linhas cada)
- [ ] **Commit 1 — `docs: criar Spec 002 para firmware ESP32-S e driver serial`**
- [ ] **Commit 2 — `chore: configurar platformio.ini e dependencia pyserial`**
- [ ] **Commit 3 — `feat(firmware): criar config, structs e helpers JSON/MAC (parte 1/3)`**
- [ ] **Commit 4 — `feat(firmware): implementar captura promiscua 802.11 e scan (parte 2/3)`**
- [ ] **Commit 5 — `feat(firmware): implementar main.cpp com comandos Serial e NDJSON (parte 3/3)`**
- [ ] **Commit 6 — `feat: adaptar schemas para normalizar payload serial ESP32-S`**
- [ ] **Commit 7 — `feat: implementar SerialTelemetrySource assincrono com fallback USB (parte 1/2)`**
- [ ] **Commit 8 — `feat: integrar SerialTelemetrySource no main.py e hub.py (parte 2/2)`**
- [ ] **Commit 9 — `test: adicionar testes do parser serial ESP32 e fallback USB`**
- [ ] **Commit 10 — `docs: atualizar architecture.md e status da Spec 002`**

---

## 4. Restrições e Segurança
- **Zero Bluetooth** no firmware e no backend.
- **Privacidade em Probe Requests:** O mascaramento `AA:BB:CC:**:**:FF` ocorre já no firmware da ESP32 antes de enviar à serial.
- **Pinagem M002:** Nenhum pino `GPIO6..11` ou saída em `34, 35, 36, 39`.

---

## 5. Critérios de Aceite
1. Com `TELEMETRY_SOURCE=serial` e a ESP32-S conectada em `/dev/ttyUSB0`, o servidor encaminha `MODE:1..5` e `CH:1..13` e transmite os dados reais para `/hud` e `/remote`.
2. Se o cabo USB for desconectado durante a execução, o backend não cai e reconecta automaticamente ao reconectar a placa.
3. Todos os testes unitários e de integração (`pytest`) passam sem falhas e nenhum commit excede 200 linhas.
