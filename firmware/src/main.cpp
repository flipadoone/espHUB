#include "wifi_capture.h"

namespace {
uint8_t g_mode = 1;
String g_cmd_buf;
uint32_t g_last_emit_ms = 0;
uint32_t g_led_off_ms = 0;
uint8_t g_mode_blinks = 0;
uint32_t g_next_blink_ms = 0;

void triggerLedPulse(uint32_t duration_ms) {
  digitalWrite(LED_PIN, HIGH);
  g_led_off_ms = millis() + duration_ms;
}

void handleCommand(const String &cmd) {
  String c = cmd;
  c.trim();
  c.toUpperCase();
  if (c.startsWith("MODE:")) {
    int m = c.substring(5).toInt();
    if (m >= 1 && m <= 5) {
      g_mode = static_cast<uint8_t>(m);
      g_mode_blinks = 4;  // 2 piscadas para sinalizar troca de modo
      g_next_blink_ms = millis();
    }
  } else if (c == "CH:AUTO" || c == "CH:0") {
    setTargetChannel(0);
    triggerLedPulse(40);
  } else if (c.startsWith("CH:")) {
    int ch = c.substring(3).toInt();
    if (ch >= 1 && ch <= 13) {
      setTargetChannel(static_cast<uint8_t>(ch));
      triggerLedPulse(40);
    }
  }
}

void pollSerialCommands() {
  while (Serial.available() > 0) {
    char ch = static_cast<char>(Serial.read());
    if (ch == '\n' || ch == '\r') {
      if (g_cmd_buf.length() > 0) { handleCommand(g_cmd_buf); g_cmd_buf = ""; }
    } else if (g_cmd_buf.length() < 32) {
      g_cmd_buf += ch;
    }
  }
}

void updateLed(uint32_t now_ms) {
  if (g_mode_blinks > 0 && now_ms >= g_next_blink_ms) {
    digitalWrite(LED_PIN, (g_mode_blinks % 2 == 0) ? HIGH : LOW);
    g_mode_blinks--;
    g_next_blink_ms = now_ms + 70;
    return;
  }
  if (g_mode_blinks == 0 && consumePacketBlink()) {
    triggerLedPulse(25);
  } else if (g_led_off_ms > 0 && now_ms >= g_led_off_ms) {
    digitalWrite(LED_PIN, LOW);
    g_led_off_ms = 0;
  }
}

void emitTelemetryLine(uint32_t now_ms) {
  static TelemetrySnapshot snap;
  takeTelemetrySnapshot(snap);
  String line;
  line.reserve(768);
  char hdr[160];
  snprintf(hdr, sizeof(hdr),
           "{\"v\":1,\"ts_ms\":%lu,\"mode\":\"0%u\",\"source\":\"serial\","
           "\"rssi\":%ld,\"noise_floor\":%ld,\"perturbation\":%.3f,\"channel\":%u,\"networks\":[",
           static_cast<unsigned long>(now_ms), g_mode, static_cast<long>(snap.rssi),
           static_cast<long>(snap.noise_floor), snap.perturbation, snap.channel);
  line += hdr;
  for (size_t i = 0; i < snap.net_count; ++i) {
    if (i > 0) line += ',';
    line += "{\"ssid\":\"";
    appendJsonEscaped(line, snap.networks[i].ssid);
    char tail[80];
    snprintf(tail, sizeof(tail), "\",\"bssid\":\"%s\",\"rssi\":%ld,\"channel\":%u}",
             snap.networks[i].bssid, static_cast<long>(snap.networks[i].rssi), snap.networks[i].channel);
    line += tail;
  }
  line += "],\"probes\":[";
  for (size_t i = 0; i < snap.probe_count; ++i) {
    if (i > 0) line += ',';
    line += "{\"client_mac_masked\":\"";
    line += snap.probes[i].mac_masked;
    line += "\",\"ssid\":\"";
    appendJsonEscaped(line, snap.probes[i].ssid);
    char tail[32];
    snprintf(tail, sizeof(tail), "\",\"hits\":%lu}", static_cast<unsigned long>(snap.probes[i].hits));
    line += tail;
  }
  line += "],\"devices\":[";
  for (size_t i = 0; i < snap.device_count; ++i) {
    if (i > 0) line += ',';
    char dev[128];
    snprintf(dev, sizeof(dev), "{\"mac_masked\":\"%s\",\"rssi\":%ld,\"channel\":%u,\"type\":\"%s\"}",
             snap.devices[i].mac_masked, static_cast<long>(snap.devices[i].rssi),
             snap.devices[i].channel, snap.devices[i].type);
    line += dev;
  }
  line += "]}";
  Serial.println(line);
}
}  // namespace

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  Serial.begin(SERIAL_BAUD);
  initWifiPromiscuous();
  triggerLedPulse(120);
}

void loop() {
  const uint32_t now_ms = millis();
  pollSerialCommands();
  tickChannelAndScan(now_ms);
  updateLed(now_ms);
  if (now_ms - g_last_emit_ms >= 150) {
    g_last_emit_ms = now_ms;
    emitTelemetryLine(now_ms);
  }
  delay(5);
}
