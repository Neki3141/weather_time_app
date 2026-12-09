#pragma once
#include <U8g2lib.h>
#include "DeviceClock.h"
#include "DisplayData.h"
#include "PollPolicy.h"
#include "display/Renderer.h"
#include "net/ServerClient.h"

// The whole device: polls the server, keeps the clock, redraws once a second.
class WeatherClockApp {
public:
    WeatherClockApp();
    void begin();
    void loop();

private:
    void poll(uint32_t nowMs);
    void drawScreen();
    PlaceView makeView(const Place& p, uint32_t nowUtc, bool stale) const;
    void logData() const;

    // Order matters: renderer_ keeps a reference to u8g2_.
    U8G2_SSD1306_128X64_NONAME_1_4W_SW_SPI u8g2_;
    Renderer renderer_;
    ServerClient server_;
    DisplayData data_;
    DeviceClock clock_;
    PollPolicy policy_;

    uint32_t nextPollMs_ = 0;
    uint32_t lastDrawMs_ = 0;
    uint32_t lastRebaseMs_ = 0;
};
