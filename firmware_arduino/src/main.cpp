#include <Arduino.h>
#include <U8g2lib.h>
#include "CivilTime.h"
#include "Contract.h"
#include "Renderer.h"
#include "ServerClient.h"
#include "View.h"
#include "config.h"
#include "secrets.h"

U8G2_SSD1306_128X64_NONAME_1_4W_SW_SPI u8g2(U8G2_R0, OLED_CLK, OLED_MOSI, OLED_CS, OLED_DC, OLED_RST);
ServerClient server(WIFI_SSID, WIFI_PASS, SERVER_HOST, SERVER_PORT);
Renderer renderer(u8g2);

DisplayData g_data;
Clock g_clock = {0, 0, false};
uint32_t g_lastOkMillis = 0;
bool g_haveData = false;
bool g_stale = false;
uint8_t g_failures = 0;

static char g_body[BODY_MAX];
static uint32_t g_nextPollMs = 0;
static uint32_t g_lastDrawMs = 0;
static uint32_t g_lastRebaseMs = 0;

static void logData() {
    Serial.print(F("OK layout="));
    Serial.print(g_data.layout);
    Serial.print(F(" places="));
    Serial.println(g_data.count);
    const uint32_t now = clockNow(g_clock, millis());
    for (uint8_t i = 0; i < g_data.count; ++i) {
        const Place& p = g_data.places[i];
        char hhmm[6];
        formatHHMM(toLocal(now, p.tz), true, hhmm);
        Serial.print(F("  "));
        Serial.print(p.city);
        Serial.print(' ');
        Serial.print(hhmm);
        Serial.print(' ');
        Serial.print(p.temp);
        Serial.print(F("C "));
        Serial.println(p.status);
    }
}

static void drawScreen();

static void pollServer(uint32_t nowMs) {
    if ((int32_t)(nowMs - g_nextPollMs) < 0) return;
    if (server.state() == NetState::WifiConnecting) return;

    // fetch() can block ~10 s when the server host is unreachable (WiFiNINA connect),
    // so show an up-to-date frame first. retryDelaySec() backs off on repeated failures.
    if (g_haveData) drawScreen();

    if (server.fetch(g_body, sizeof g_body) && parseDisplayJson(g_body, g_data)) {
        const uint32_t ms = millis();
        clockSync(g_clock, g_data.utc, ms);
        g_lastOkMillis = ms;
        g_stale = false;
        g_failures = 0;
        g_haveData = true;
        renderer.setTwoPlaces(effectiveLayout(g_data) == 2);
        logData();
    } else {
        if (g_failures < 255) ++g_failures;
        Serial.println(F("poll failed"));
    }
    g_nextPollMs = millis() + (uint32_t)retryDelaySec(g_failures, g_data.poll, g_haveData) * 1000UL;
}

static PlaceView makeView(const Place& p, uint32_t nowUtc, bool stale) {
    PlaceView v;
    v.place = &p;
    v.local = toLocal(nowUtc, p.tz);
    v.stale = stale;
    return v;
}

static void drawScreen() {
    const uint32_t now = clockNow(g_clock, millis());
    g_stale = staleLatch(g_stale, g_lastOkMillis, millis());
    const bool stale = g_stale;
    Frame f;
    burnInOffset(now, f.dx, f.dy);
    f.colon = now % 2 == 0;
    if (renderer.twoPlaces()) {
        f.views[0] = makeView(g_data.places[0], now, stale);
        f.views[1] = makeView(g_data.places[1], now, stale);
    } else {
        f.views[0] = makeView(g_data.places[placeIndex(g_data, now)], now, stale);
        f.views[1] = f.views[0];
    }
    renderer.draw(f);
}

void setup() {
    Serial.begin(115200);
    u8g2.begin();
    renderer.splash("WIFI...");
    server.begin();
}

void loop() {
    const uint32_t nowMs = millis();
    server.maintain(nowMs);
    if ((uint32_t)(nowMs - g_lastRebaseMs) >= 3600000UL) { // keep the clock valid through long outages
        g_lastRebaseMs = nowMs;
        if (g_haveData) clockRebase(g_clock, nowMs);
    }
    pollServer(nowMs);

    if ((uint32_t)(millis() - g_lastDrawMs) >= 1000UL) {
        g_lastDrawMs = millis();
        if (!g_haveData) {
            renderer.splash(server.state() == NetState::WifiConnecting ? "WIFI..." : "SERVER...");
        } else {
            drawScreen();
        }
    }
}
