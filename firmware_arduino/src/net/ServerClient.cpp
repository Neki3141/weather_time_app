#include "ServerClient.h"
#include <Arduino.h>
#include <WiFiNINA.h>
#include "config.h"

ServerClient::ServerClient(const char* ssid, const char* pass, const char* host, uint16_t port)
    : ssid_(ssid), pass_(pass), host_(host), port_(port) {}

void ServerClient::begin() {
    if (WiFi.status() == WL_NO_MODULE) {
        Serial.println(F("WiFi module not found"));
        return;
    }
    WiFi.setTimeout(HTTP_TIMEOUT_MS);
    connectWifi();
}

void ServerClient::connectWifi() {
    lastWifiAttempt_ = millis();
    Serial.print(F("WiFi connecting to "));
    Serial.println(ssid_);
    WiFi.begin(ssid_, pass_);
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
