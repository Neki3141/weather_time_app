#pragma once
#include <stddef.h>
#include <stdint.h>

enum class NetState : uint8_t { WifiConnecting, ServerWaiting, Ok };

// WiFi + HTTP only. Knows nothing about the display.
class ServerClient {
public:
    ServerClient(const char* ssid, const char* pass, const char* host, uint16_t port);

    void begin();
    // Retries WiFi.begin at most every WIFI_RETRY_MS while disconnected.
    void maintain(uint32_t millisNow);
    // GET API_PATH into body (NUL-terminated). False on no WiFi, timeout, non-200 or overflow.
    bool fetch(char* body, size_t cap);
    NetState state() const;

private:
    void connectWifi();

    const char* ssid_;
    const char* pass_;
    const char* host_;
    uint16_t port_;
    uint32_t lastWifiAttempt_ = 0;
    bool hadSuccess_ = false;
};
