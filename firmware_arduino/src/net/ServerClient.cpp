#include "ServerClient.h"
#include <Arduino.h>
#include <WiFiNINA.h>
#include "config.h"

ServerClient::ServerClient(const char* ssid, const char* pass, const char* host, uint16_t port, const char* deviceKey)
    : ssid_(ssid), pass_(pass), host_(host), port_(port), deviceKey_(deviceKey) {}

void ServerClient::begin() {
    if (WiFi.status() == WL_NO_MODULE) {
        Serial.println(F("WiFi module not found"));
        return;
    }
    Serial.print(F("WiFi firmware "));
    Serial.println(WiFi.firmwareVersion());
    // Note: this is the join timeout for WiFi.begin(), not an HTTP timeout.
    WiFi.setTimeout(WIFI_JOIN_TIMEOUT_MS);
    logScan();
    connectWifi();
}

// One-time diagnostic: how the module sees our network.
// enc: 2 = WPA (TKIP), 4 = WPA2 (CCMP), 8 = WPA/WPA2 auto, 5 = WEP, 7 = open, other = unsupported (e.g. WPA3)
void ServerClient::logScan() {
    const int8_t n = WiFi.scanNetworks();
    bool found = false;
    for (int8_t i = 0; i < n; ++i) {
        const bool match = strcmp(WiFi.SSID(i), ssid_) == 0;
        found = found || match;
        Serial.print(match ? F("Scan* '") : F("Scan  '"));
        Serial.print(WiFi.SSID(i));
        Serial.print(F("' ch "));
        Serial.print(WiFi.channel(i));
        Serial.print(F(" rssi "));
        Serial.print(WiFi.RSSI(i));
        Serial.print(F(" enc "));
        Serial.println(WiFi.encryptionType(i));
    }
    if (!found) {
        Serial.print(F("Scan: SSID not seen, networks found: "));
        Serial.println(n);
    }
}

void ServerClient::connectWifi() {
    lastWifiAttempt_ = millis();
    Serial.print(F("WiFi connecting to "));
    Serial.println(ssid_);
    const uint8_t st = WiFi.begin(ssid_, pass_);
    // 3 = connected, 1 = SSID not found (wrong name or 5 GHz), 4 = failed (wrong password), 0 = still trying
    Serial.print(F("WiFi status "));
    Serial.println(st);
    if (st == WL_CONNECTED) {
        Serial.print(F("IP "));
        Serial.println(WiFi.localIP());
    }
}

void ServerClient::maintain(uint32_t millisNow) {
    if (WiFi.status() == WL_CONNECTED) return;
    if ((uint32_t)(millisNow - lastWifiAttempt_) >= WIFI_RETRY_MS) connectWifi();
}

bool ServerClient::fetch(char* body, size_t cap) {
    if (WiFi.status() != WL_CONNECTED) return false;

    WiFiClient client;
    client.setTimeout(HTTP_TIMEOUT_MS);
    if (!client.connect(host_, port_)) {
        Serial.println(F("HTTP connect failed"));
        return false;
    }
    client.print(F("GET " API_PATH " HTTP/1.0\r\nHost: "));
    client.print(host_);
    client.print(F("\r\nX-Device-Key: "));
    client.print(deviceKey_);
    client.print(F("\r\nConnection: close\r\n\r\n"));

    char status[16];
    size_t n = client.readBytesUntil('\n', status, sizeof status - 1);
    status[n] = '\0';
    if (strstr(status, " 200") == nullptr) {
        Serial.print(F("HTTP bad status: "));
        Serial.println(status);
        client.stop();
        return false;
    }
    if (!client.find((char*)"\r\n\r\n")) {
        client.stop();
        return false;
    }

    size_t len = 0;
    bool overflow = false;
    const uint32_t deadline = millis() + HTTP_TIMEOUT_MS;
    while ((client.connected() || client.available()) && (int32_t)(millis() - deadline) < 0) {
        while (client.available()) {
            int c = client.read();
            if (c < 0) break;
            if (len + 1 >= cap) {
                overflow = true;
                break;
            }
            body[len++] = (char)c;
        }
        if (overflow) break;
    }
    body[len] = '\0';
    client.stop();

    if (overflow) {
        Serial.println(F("HTTP body too large"));
        return false;
    }
    if (len == 0) return false;
    hadSuccess_ = true;
    return true;
}

NetState ServerClient::state() const {
    if (WiFi.status() != WL_CONNECTED) return NetState::WifiConnecting;
    return hadSuccess_ ? NetState::Ok : NetState::ServerWaiting;
}
