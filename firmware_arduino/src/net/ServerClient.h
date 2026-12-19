#pragma once
#include <stddef.h>
#include <stdint.h>

/**
 * @brief Connection state shown on the splash screen.
 */
enum class NetState : uint8_t {
    WifiConnecting,  /**< WiFi is not connected. */
    ServerWaiting,   /**< WiFi is up but the server has never answered. */
    Ok               /**< WiFi is up and the server has answered at least once. */
};

/**
 * @brief WiFi (WiFiNINA) and HTTP only. Knows nothing about the display.
 */
class ServerClient {
public:
    /**
     * @brief Stores the connection settings; touches no hardware yet.
     * @param ssid WiFi network name; the string must outlive the client.
     * @param pass WiFi password; the string must outlive the client.
     * @param host Server IP or host name; the string must outlive the client.
     * @param port Server TCP port.
     * @param deviceKey Device key; the string must outlive the client.
     */
    ServerClient(const char* ssid, const char* pass, const char* host, uint16_t port, const char* deviceKey);

    /**
     * @brief Checks the WiFi module, logs a network scan to serial and starts the first join.
     * @note Blocks for the scan plus up to WIFI_JOIN_TIMEOUT_MS.
     * @note Does nothing (after logging) if the WiFi module is not found.
     */
    void begin();

    /**
     * @brief Retries the WiFi join while disconnected, at most once every WIFI_RETRY_MS.
     * @param millisNow Current millis().
     * @note Each retry blocks up to WIFI_JOIN_TIMEOUT_MS.
     */
    void maintain(uint32_t millisNow);

    /**
     * @brief Downloads GET API_PATH from the server.
     * @param body Buffer that receives the response body, NUL-terminated.
     * @param cap  Size of body in bytes.
     * @return true if a non-empty body arrived; false on no WiFi, connect failure,
     *         non-200 status, missing headers, an empty body or a body that doesn't fit in cap.
     * @note Can block about 10 s inside WiFiNINA when the server is unreachable.
     * @note Success only means bytes arrived; the caller still has to parse them.
     */
    bool fetch(char* body, size_t cap);

    /**
     * @brief Returns the current connection state.
     * @return WifiConnecting, ServerWaiting or Ok.
     */
    NetState state() const;

private:
    /** @brief Calls WiFi.begin() (blocking up to WIFI_JOIN_TIMEOUT_MS) and logs the result. */
    void connectWifi();

    /** @brief Logs every network the module can see (name, channel, RSSI, encryption) to serial. */
    void logScan();

    const char* ssid_;              /**< WiFi network name, not owned. */
    const char* pass_;              /**< WiFi password, not owned. */
    const char* host_;              /**< Server host, not owned. */
    const char* deviceKey_;         /**< Device key, not owned. */
    uint16_t port_;                 /**< Server TCP port. */
    uint32_t lastWifiAttempt_ = 0;  /**< millis() of the last WiFi.begin() call. */
    bool hadSuccess_ = false;       /**< True after the first fetch() that returned a body. */
};
