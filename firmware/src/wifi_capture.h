#pragma once

#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>

constexpr uint8_t LED_PIN = 2;
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr size_t MAX_NETWORKS = 8;
constexpr size_t MAX_PROBES = 8;
constexpr size_t MAX_DEVICES = 12;

struct WifiNetworkEntry {
  char ssid[33];
  char bssid[18];
  int32_t rssi;
  uint8_t channel;
};

struct ProbeEntry {
  char mac_masked[18];
  char ssid[33];
  uint32_t hits;
};

struct DeviceEntry {
  char mac_masked[18];
  int32_t rssi;
  uint8_t channel;
  char type[8];
};

struct TelemetrySnapshot {
  int32_t rssi;
  int32_t noise_floor;
  float perturbation;
  uint8_t channel;
  uint32_t pkt_count;
  size_t net_count;
  WifiNetworkEntry networks[MAX_NETWORKS];
  size_t probe_count;
  ProbeEntry probes[MAX_PROBES];
  size_t device_count;
  DeviceEntry devices[MAX_DEVICES];
};

void maskMac(const uint8_t mac[6], char *out, size_t out_len);
void appendJsonEscaped(String &dst, const char *src);
void initWifiPromiscuous();
void setTargetChannel(uint8_t ch);
void tickChannelAndScan(uint32_t now_ms);
bool consumePacketBlink();
void takeTelemetrySnapshot(TelemetrySnapshot &out);
