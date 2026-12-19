#pragma once

/**
 * @file config.h
 * @brief Fixed build settings: OLED wiring, network timeouts and the API path.
 * @note Per-network values (WiFi credentials, server address) live in secrets.h instead.
 */

// OLED (SSD1315, driven as SSD1306) on software SPI.
#define OLED_CLK 13   /**< Arduino pin wired to the OLED module's D0 (SPI clock). */
#define OLED_MOSI 11  /**< Arduino pin wired to the OLED module's D1 (SPI data). */
#define OLED_CS 10    /**< Arduino pin wired to the OLED chip select. */
#define OLED_DC 9     /**< Arduino pin wired to the OLED data/command select. */
#define OLED_RST 8    /**< Arduino pin wired to the OLED reset. */
/** @brief OLED brightness, 0-255. Kept low on purpose: dimmer pixels wear (burn in) much more slowly. */
#define OLED_CONTRAST 16

#define SERIAL_BAUD 9600  /**< Serial log speed; must match monitor_speed in platformio.ini. */

#define HTTP_TIMEOUT_MS 3000UL  /**< Stream read timeout and body-read deadline for one HTTP request, in ms. */
#define WIFI_RETRY_MS 30000UL   /**< Minimum time between WiFi join attempts while disconnected, in ms. */
/** @brief How long WiFi.begin() blocks waiting for the join (scan + WPA + DHCP), in ms. */
#define WIFI_JOIN_TIMEOUT_MS 15000UL
#define BODY_MAX 512             /**< Size of the HTTP body buffer in bytes, NUL included; larger bodies are rejected. */
#define API_PATH "/api/display"  /**< Path requested on SERVER_HOST:SERVER_PORT (device↔server contract v1). */
