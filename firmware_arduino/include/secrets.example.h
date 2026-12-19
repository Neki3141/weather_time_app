#pragma once
/**
 * @file secrets.example.h
 * @brief Template for the per-network settings.
 * @note Copy to include/secrets.h (git-ignored) and fill in; the build includes secrets.h, not this file.
 */
#define WIFI_SSID "your-wifi-name"      /**< WiFi network name, exact spelling and case; must be a 2.4 GHz network. */
#define WIFI_PASS "your-wifi-password"  /**< WiFi password. */
#define SERVER_HOST "192.168.1.10"      /**< IP of the CasaOS app or tools/fake_server.py. */
#define SERVER_PORT 8000                /**< TCP port the server listens on. */
#define DEVICE_KEY "paste-key-from-POST-/api/devices" /**< Device key obtained from the server when registering the device. */