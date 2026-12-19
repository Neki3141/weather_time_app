#include "WeatherClockApp.h"
#include <Arduino.h>
#include "schedule/BurnIn.h"
#include "config.h"
#include "secrets.h"

namespace {
char g_body[BODY_MAX]; // HTTP body buffer; kept out of the stack

const uint32_t kMsPerSec = 1000UL;
const uint32_t kMonitorWaitMs = 1000UL;          // after boot, time to open the serial monitor
const uint32_t kRedrawEveryMs = kMsPerSec;       // the clock shows minutes; 1 s keeps it on time
const uint32_t kRebaseEveryMs = 60UL * 60 * kMsPerSec;  // hourly: keeps the clock valid through long outages
} // namespace

WeatherClockApp::WeatherClockApp()
    : u8g2_(U8G2_R0, OLED_CLK, OLED_MOSI, OLED_CS, OLED_DC, OLED_RST),
      renderer_(u8g2_),
      server_(WIFI_SSID, WIFI_PASS, SERVER_HOST, SERVER_PORT, DEVICE_KEY) {}

void WeatherClockApp::begin() {
    Serial.begin(SERIAL_BAUD);
    delay(kMonitorWaitMs);
    Serial.println(F("WeatherClockApp starting..."));
    u8g2_.begin();
    u8g2_.setContrast(OLED_CONTRAST); // dim on purpose: slows OLED burn-in
    renderer_.splash("Initializing...");
    server_.begin();
}

void WeatherClockApp::loop() {
    const uint32_t nowMs = millis();
    server_.maintain(nowMs);
    if ((uint32_t)(nowMs - lastRebaseMs_) >= kRebaseEveryMs) {
        lastRebaseMs_ = nowMs;
        if (policy_.hasData()) clock_.rebase(nowMs);
    }
    poll(nowMs);

    if ((uint32_t)(millis() - lastDrawMs_) >= kRedrawEveryMs) {
        lastDrawMs_ = millis();
        if (!policy_.hasData()) {
            renderer_.splash(server_.state() == NetState::WifiConnecting ? "WIFI..." : "SERVER...");
        } else {
            drawScreen();
        }
    }
}

void WeatherClockApp::poll(uint32_t nowMs) {
    if ((int32_t)(nowMs - nextPollMs_) < 0) return;
    if (server_.state() == NetState::WifiConnecting) return;

    // fetch() can block ~10 s when the server host is unreachable (WiFiNINA connect),
    // so show an up-to-date frame first. PollPolicy backs off on repeated failures.
    if (policy_.hasData()) drawScreen();

    if (server_.fetch(g_body, sizeof g_body) && data_.parse(g_body)) {
        const uint32_t ms = millis();
        clock_.sync(data_.utc(), ms);
        policy_.onSuccess(ms);
        renderer_.setTwoPlaces(data_.twoPlaces());
        logData();
    } else {
        policy_.onFailure();
        Serial.println(F("poll failed"));
    }
    nextPollMs_ = millis() + (uint32_t)policy_.nextDelaySec(data_.poll()) * kMsPerSec;
}

PlaceView WeatherClockApp::makeView(const Place& p, uint32_t nowUtc, bool stale) const {
    PlaceView v;
    v.place = &p;
    v.local = LocalTime::fromUtc(nowUtc, p.tz());
    v.stale = stale;
    return v;
}

void WeatherClockApp::drawScreen() {
    const uint32_t now = clock_.now(millis());
    const bool stale = policy_.isStale(millis());
    Frame f;
    BurnIn::offset(now, f.dx, f.dy);
    if (renderer_.twoPlaces()) {
        f.views[0] = makeView(data_.place(0), now, stale);
        f.views[1] = makeView(data_.place(1), now, stale);
    } else {
        f.views[0] = makeView(data_.place(data_.placeIndex(now)), now, stale);
        f.views[1] = f.views[0];
    }
    renderer_.draw(f);
}

void WeatherClockApp::logData() const {
    Serial.print(F("OK layout="));
    Serial.print(data_.requestedLayout());
    Serial.print(F(" places="));
    Serial.println(data_.count());
    const uint32_t now = clock_.now(millis());
    for (uint8_t i = 0; i < data_.count(); ++i) {
        const Place& p = data_.place(i);
        char hhmm[6];
        LocalTime::fromUtc(now, p.tz()).formatHHMM(true, hhmm);
        Serial.print(F("  "));
        Serial.print(p.city());
        Serial.print(' ');
        Serial.print(hhmm);
        Serial.print(' ');
        Serial.print(p.temp());
        Serial.print(F("C "));
        Serial.println(p.status());
    }
}
