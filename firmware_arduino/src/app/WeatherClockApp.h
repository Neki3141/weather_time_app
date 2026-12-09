#pragma once
#include <U8g2lib.h>
#include "clock/DeviceClock.h"
#include "contract/DisplayData.h"
#include "schedule/PollPolicy.h"
#include "display/Renderer.h"
#include "net/ServerClient.h"

/**
 * @brief The whole device: polls the server, keeps the clock and redraws once a second.
 * @note Create exactly one instance (main.cpp does) and call begin() from setup(), loop() from loop().
 */
class WeatherClockApp {
public:
    /** @brief Sets up the display driver and server client from config.h and secrets.h; touches no hardware yet. */
    WeatherClockApp();

    /**
     * @brief Starts serial (9600 baud), the OLED and WiFi.
     * @note Blocks for about 1 s (serial wait) plus the WiFi scan and up to WIFI_JOIN_TIMEOUT_MS for the first join.
     */
    void begin();

    /**
     * @brief Runs one pass: keeps WiFi up, polls when due and redraws once a second.
     * @note A poll can block for several seconds when the server is unreachable.
     */
    void loop();

private:
    /**
     * @brief Fetches and parses /api/display if a poll is due and WiFi is up.
     * @param nowMs Current millis().
     */
    void poll(uint32_t nowMs);

    /** @brief Builds a Frame for the current second and draws it with the active layout. */
    void drawScreen();

    /**
     * @brief Bundles one place with its local time for drawing.
     * @param p      The place.
     * @param nowUtc Current Unix time in seconds.
     * @param stale  true to show NO DATA instead of the weather.
     * @return The view; it points at p, so p must outlive it.
     */
    PlaceView makeView(const Place& p, uint32_t nowUtc, bool stale) const;

    /** @brief Prints the freshly parsed data to serial. */
    void logData() const;

    // Order matters: renderer_ keeps a reference to u8g2_.
    U8G2_SSD1306_128X64_NONAME_1_4W_SW_SPI u8g2_;  /**< OLED driver, page-buffer mode, software SPI. */
    Renderer renderer_;                             /**< Draws splash screens and layouts on u8g2_. */
    ServerClient server_;                           /**< WiFi and HTTP. */
    DisplayData data_;                              /**< Last successfully parsed server data. */
    DeviceClock clock_;                             /**< Local clock anchored to server time. */
    PollPolicy policy_;                             /**< Poll timing, backoff and stale state. */

    uint32_t nextPollMs_ = 0;    /**< millis() when the next poll is due. */
    uint32_t lastDrawMs_ = 0;    /**< millis() of the last redraw. */
    uint32_t lastRebaseMs_ = 0;  /**< millis() of the last hourly clock rebase. */
};
