# M002 — Hardware Oficial ESP32-S v1.3

- **Tags:** `hardware`, `esp32`, `serial`, `pinout`
- **Problema:** Evitar erros de flash, travamento de boot e mapeamento incorreto de pinos na placa oficial do projeto.
- **Solução:**
  - **Placa:** ESP32-S CH340 38-pin v1.3 (módulo `ESP-WROOM-32`, target `esp32` / board `nodemcu-32s`).
  - **Serial:** Conversor CH340 em `/dev/ttyUSB0` a `115200` baud (`UART0` nos pinos `GPIO1`/TX e `GPIO3`/RX).
  - **Pinagem:** LED onboard em `GPIO2`; botão `BOOT` em `GPIO0`; `GPIO34`, `35`, `36` e `39` são apenas entrada (`input-only`, sem pull-up/pull-down interno).
- **Armadilha:** **NUNCA** usar `GPIO6..11` (conectados à Flash SPI interna — causam crash/bootloop imediato) e evitar nível baixo forçado no `GPIO0` durante o boot.
