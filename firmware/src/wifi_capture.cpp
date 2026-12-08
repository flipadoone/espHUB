#include "wifi_capture.h"

#include <cstring>

namespace {
portMUX_TYPE g_mux = portMUX_INITIALIZER_UNLOCKED;
TelemetrySnapshot g_snap = {-90, -95, 0.0f, 1, 0, 0, {}, 0, {}, 0, {}};
int32_t g_win_min_rssi = 0;
int32_t g_win_max_rssi = -127;
uint32_t g_win_pkts = 0;
volatile bool g_pkt_blink = false;
uint8_t g_locked_ch = 0;
uint8_t g_hop_ch = 1;
uint32_t g_last_hop_ms = 0;
uint32_t g_last_scan_ms = 0;
size_t g_probe_cursor = 0;
size_t g_device_cursor = 0;

void recordDeviceLocked(const uint8_t *mac, int32_t rssi, uint8_t ch, const char *dev_type) {
  if ((mac[0] & 0x01) != 0) return;  // ignore multicast/broadcast
  char masked[18];
  maskMac(mac, masked, sizeof(masked));
  for (size_t i = 0; i < g_snap.device_count; ++i) {
    if (strcmp(g_snap.devices[i].mac_masked, masked) == 0) {
      g_snap.devices[i].rssi = rssi;
      g_snap.devices[i].channel = ch;
      strncpy(g_snap.devices[i].type, dev_type, sizeof(g_snap.devices[i].type) - 1);
      g_snap.devices[i].type[7] = '\0';
      return;
    }
  }
  size_t idx = (g_snap.device_count < MAX_DEVICES) ? g_snap.device_count++ : (g_device_cursor++ % MAX_DEVICES);
  strncpy(g_snap.devices[idx].mac_masked, masked, sizeof(g_snap.devices[idx].mac_masked) - 1);
  g_snap.devices[idx].mac_masked[17] = '\0';
  g_snap.devices[idx].rssi = rssi;
  g_snap.devices[idx].channel = ch;
  strncpy(g_snap.devices[idx].type, dev_type, sizeof(g_snap.devices[idx].type) - 1);
  g_snap.devices[idx].type[7] = '\0';
}

void recordProbeLocked(const uint8_t *mac, const char *ssid) {
  char masked[18];
  maskMac(mac, masked, sizeof(masked));
  for (size_t i = 0; i < g_snap.probe_count; ++i) {
    if (strcmp(g_snap.probes[i].mac_masked, masked) == 0 &&
        strcmp(g_snap.probes[i].ssid, ssid) == 0) {
      g_snap.probes[i].hits++;
      return;
    }
  }
  size_t idx = (g_snap.probe_count < MAX_PROBES) ? g_snap.probe_count++ : (g_probe_cursor++ % MAX_PROBES);
  strncpy(g_snap.probes[idx].mac_masked, masked, sizeof(g_snap.probes[idx].mac_masked) - 1);
  g_snap.probes[idx].mac_masked[17] = '\0';
  strncpy(g_snap.probes[idx].ssid, ssid, sizeof(g_snap.probes[idx].ssid) - 1);
  g_snap.probes[idx].ssid[32] = '\0';
  g_snap.probes[idx].hits = 1;
}

void promiscuousRxCb(void *buf, wifi_promiscuous_pkt_type_t type) {
  if (!buf) return;
  const auto *pkt = reinterpret_cast<const wifi_promiscuous_pkt_t *>(buf);
  const int32_t rssi = pkt->rx_ctrl.rssi;
  const int32_t nf = (pkt->rx_ctrl.noise_floor != 0) ? pkt->rx_ctrl.noise_floor : -95;
  const uint8_t pkt_ch = pkt->rx_ctrl.channel ? static_cast<uint8_t>(pkt->rx_ctrl.channel) : g_hop_ch;

  char probe_ssid[33] = {0};
  bool is_probe = false;
  const char *dev_type = nullptr;
  if (type == WIFI_PKT_MGMT && pkt->rx_ctrl.sig_len >= 26) {
    const uint8_t sub = pkt->payload[0] & 0xFC;
    if (sub == 0x40) {
      is_probe = true;
      dev_type = "client";
      if (pkt->payload[24] == 0x00 && pkt->payload[25] > 0) {
        size_t slen = min<size_t>(pkt->payload[25], 32);
        if (26 + slen <= pkt->rx_ctrl.sig_len) memcpy(probe_ssid, pkt->payload + 26, slen);
      }
      if (probe_ssid[0] == '\0') strncpy(probe_ssid, "<wildcard>", sizeof(probe_ssid) - 1);
    } else if (sub == 0x80) {
      dev_type = "ap";
    }
  } else if (type == WIFI_PKT_DATA && pkt->rx_ctrl.sig_len >= 24) {
    const bool to_ds = (pkt->payload[1] & 0x01) != 0;
    const bool from_ds = (pkt->payload[1] & 0x02) != 0;
    dev_type = (from_ds && !to_ds) ? "ap" : "client";
  }

  portENTER_CRITICAL(&g_mux);
  g_snap.noise_floor = nf;
  g_win_pkts++;
  if (g_win_pkts == 1 || rssi < g_win_min_rssi) g_win_min_rssi = rssi;
  if (g_win_pkts == 1 || rssi > g_win_max_rssi) { g_win_max_rssi = rssi; g_snap.rssi = rssi; }
  g_pkt_blink = true;
  if (is_probe) recordProbeLocked(pkt->payload + 10, probe_ssid);
  if (dev_type != nullptr && pkt->rx_ctrl.sig_len >= 16) recordDeviceLocked(pkt->payload + 10, rssi, pkt_ch, dev_type);
  portEXIT_CRITICAL(&g_mux);
}
}  // namespace

void maskMac(const uint8_t mac[6], char *out, size_t out_len) {
  snprintf(out, out_len, "%02X:%02X:%02X:%02X:%02X:%02X", mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

void appendJsonEscaped(String &dst, const char *src) {
  for (const char *p = src; *p; ++p) {
    const unsigned char c = static_cast<unsigned char>(*p);
    if (c == '"' || c == '\\') { dst += '\\'; dst += static_cast<char>(c); }
    else if (c >= 0x20 && c < 0x7F) { dst += static_cast<char>(c); }
    else { dst += ' '; }
  }
}

void initWifiPromiscuous() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect(true, true);
  delay(50);
  esp_wifi_set_promiscuous(false);
  wifi_promiscuous_filter_t filt = {.filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_DATA};
  esp_wifi_set_promiscuous_filter(&filt);
  esp_wifi_set_promiscuous_rx_cb(&promiscuousRxCb);
  esp_wifi_set_channel(g_hop_ch, WIFI_SECOND_CHAN_NONE);
  esp_wifi_set_promiscuous(true);
  WiFi.scanNetworks(true, true);
  g_last_scan_ms = millis();
}

void setTargetChannel(uint8_t ch) {
  g_locked_ch = (ch >= 1 && ch <= 13) ? ch : 0;
  const uint8_t apply_ch = g_locked_ch ? g_locked_ch : g_hop_ch;
  esp_wifi_set_channel(apply_ch, WIFI_SECOND_CHAN_NONE);
  portENTER_CRITICAL(&g_mux);
  g_snap.channel = apply_ch;
  portEXIT_CRITICAL(&g_mux);
}

void tickChannelAndScan(uint32_t now_ms) {
  const int16_t scan_res = WiFi.scanComplete();
  if (scan_res >= 0) {
    const size_t count = min<size_t>(scan_res, MAX_NETWORKS);
    portENTER_CRITICAL(&g_mux);
    g_snap.net_count = count;
    for (size_t i = 0; i < count; ++i) {
      strncpy(g_snap.networks[i].ssid, WiFi.SSID(i).c_str(), 32);
      g_snap.networks[i].ssid[32] = '\0';
      strncpy(g_snap.networks[i].bssid, WiFi.BSSIDstr(i).c_str(), 17);
      g_snap.networks[i].bssid[17] = '\0';
      g_snap.networks[i].rssi = WiFi.RSSI(i);
      g_snap.networks[i].channel = static_cast<uint8_t>(WiFi.channel(i));
    }
    portEXIT_CRITICAL(&g_mux);
    WiFi.scanDelete();
    esp_wifi_set_promiscuous(true);
  } else if (scan_res != WIFI_SCAN_RUNNING && now_ms - g_last_scan_ms >= 6000) {
    WiFi.scanNetworks(true, true);
    g_last_scan_ms = now_ms;
  }

  if (g_locked_ch == 0 && scan_res != WIFI_SCAN_RUNNING && now_ms - g_last_hop_ms >= 250) {
    g_hop_ch = (g_hop_ch % 13) + 1;
    esp_wifi_set_channel(g_hop_ch, WIFI_SECOND_CHAN_NONE);
    portENTER_CRITICAL(&g_mux);
    g_snap.channel = g_hop_ch;
    portEXIT_CRITICAL(&g_mux);
    g_last_hop_ms = now_ms;
  }
}

bool consumePacketBlink() {
  portENTER_CRITICAL(&g_mux);
  const bool hit = g_pkt_blink;
  g_pkt_blink = false;
  portEXIT_CRITICAL(&g_mux);
  return hit;
}

void takeTelemetrySnapshot(TelemetrySnapshot &out) {
  portENTER_CRITICAL(&g_mux);
  const float span = (g_win_pkts > 1) ? static_cast<float>(abs(g_win_max_rssi - g_win_min_rssi)) : 0.0f;
  const float density = min(1.0f, static_cast<float>(g_win_pkts) / 40.0f);
  g_snap.perturbation = min(1.0f, (span / 30.0f) * 0.6f + density * 0.4f);
  g_snap.pkt_count = g_win_pkts;
  if (g_win_pkts == 0) {
    int32_t best = -95;
    for (size_t i = 0; i < g_snap.net_count; ++i) best = max(best, g_snap.networks[i].rssi);
    for (size_t i = 0; i < g_snap.device_count; ++i) best = max(best, g_snap.devices[i].rssi);
    g_snap.rssi = best;
  }
  out = g_snap;
  g_win_pkts = 0;
  g_win_min_rssi = 0;
  g_win_max_rssi = -127;
  portEXIT_CRITICAL(&g_mux);
}
