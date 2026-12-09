#include <Arduino.h>
#include <U8g2lib.h>
#include "CivilTime.h"
#include "Contract.h"
#include "ServerClient.h"
#include "View.h"
#include "config.h"
#include "secrets.h"

U8G2_SSD1306_128X64_NONAME_1_4W_SW_SPI u8g2(U8G2_R0, OLED_CLK, OLED_MOSI, OLED_CS, OLED_DC, OLED_RST);
ServerClient server(WIFI_SSID, WIFI_PASS, SERVER_HOST, SERVER_PORT);

DisplayData g_data;
Clock g_clock = {0, 0, false};
uint32_t g_lastOkMillis = 0;
bool g_haveData = false;

static char g_body[BODY_MAX];
static uint32_t g_nextPollMs = 0;
static uint32_t g_lastDrawMs = 0;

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

static void pollServer(uint32_t nowMs) {
    if ((int32_t)(nowMs - g_nextPollMs) < 0) return;
    if (server.state() == NetState::WifiConnecting) return;

    uint16_t waitS = g_haveData ? g_data.poll : FIRST_POLL_RETRY_S;
    if (server.fetch(g_body, sizeof g_body) && parseDisplayJson(g_body, g_data)) {
        const uint32_t ms = millis();
        clockSync(g_clock, g_data.utc, ms);
        g_lastOkMillis = ms;
        g_haveData = true;
        waitS = g_data.poll;
        logData();
    } else {
        Serial.println(F("poll failed"));
    }
    g_nextPollMs = millis() + (uint32_t)waitS * 1000UL;
}

static void drawSplash(const char* msg) {
    u8g2.setFont(u8g2_font_6x10_tr);
    const int16_t w = u8g2.getStrWidth(msg);
    u8g2.firstPage();
    do {
        u8g2.drawStr((128 - w) / 2, 36, msg);
    } while (u8g2.nextPage());
}

// Temporary screen until the layouts exist (Task 6).
static void drawTemporary() {
    const uint32_t now = clockNow(g_clock, millis());
    const Place& p = g_data.places[placeIndex(g_data, now)];
    char hhmm[6];
    formatHHMM(toLocal(now, p.tz), now % 2 == 0, hhmm);
    u8g2.setFont(u8g2_font_6x10_tr);
    u8g2.firstPage();
    do {
        u8g2.drawStr(0, 12, p.city);
        u8g2.drawStr(0, 36, hhmm);
    } while (u8g2.nextPage());
}

void setup() {
    Serial.begin(115200);
    u8g2.begin();
    drawSplash("WIFI...");
    server.begin();
}

void loop() {
    const uint32_t nowMs = millis();
    server.maintain(nowMs);
    pollServer(nowMs);

    if ((uint32_t)(millis() - g_lastDrawMs) >= 1000UL) {
        g_lastDrawMs = millis();
        if (!g_haveData) {
            drawSplash(server.state() == NetState::WifiConnecting ? "WIFI..." : "SERVER...");
        } else {
            drawTemporary();
        }
    }
}
