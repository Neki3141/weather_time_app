#include "View.h"
#include <stdio.h>
#include <string.h>

IconId iconFor(const char* code, const char* status) {
    if (!code || strlen(code) < 2) return IconId::Unknown;
    const int n = (code[0] - '0') * 10 + (code[1] - '0');
    const bool night = code[2] == 'n';
    switch (n) {
        case 1: return night ? IconId::Moon : IconId::Sun;
        case 2: return IconId::PartlyCloudy;
        case 3:
        case 4: return IconId::Cloud;
        case 9: return (status && strncmp(status, "DRIZZLE", 7) == 0) ? IconId::Drizzle : IconId::Rain;
        case 10: return IconId::Rain;
        case 11: return IconId::Storm;
        case 13: return IconId::Snow;
        case 50: return IconId::Fog;
        default: return IconId::Unknown;
    }
}

void clockSync(Clock& c, uint32_t utc, uint32_t millisNow) {
    c.baseUtc = utc;
    c.baseMillis = millisNow;
    c.valid = true;
}

uint32_t clockNow(const Clock& c, uint32_t millisNow) {
    return c.baseUtc + (uint32_t)(millisNow - c.baseMillis) / 1000UL;
}

void clockRebase(Clock& c, uint32_t millisNow) {
    const uint32_t secs = (uint32_t)(millisNow - c.baseMillis) / 1000UL;
    c.baseUtc += secs;
    c.baseMillis += secs * 1000UL;
}

uint8_t effectiveLayout(const DisplayData& d) {
    return (d.layout == 2 && d.count == 2) ? 2 : 1;
}

uint8_t placeIndex(const DisplayData& d, uint32_t nowUtc) {
    if (d.count < 2 || d.rotate == 0) return 0;
    return (uint8_t)((nowUtc / d.rotate) % d.count);
}

bool isStale(uint32_t lastOkMillis, uint32_t millisNow) {
    return (uint32_t)(millisNow - lastOkMillis) >= kStaleAfterMs;
}

bool staleLatch(bool wasStale, uint32_t lastOkMillis, uint32_t millisNow) {
    return wasStale || isStale(lastOkMillis, millisNow);
}

uint16_t retryDelaySec(uint8_t failures, uint16_t poll, bool haveData) {
    if (!haveData) return 10;
    if (failures >= 3) return poll > 300 ? poll : 300;
    if (failures == 2) return poll > 120 ? poll : 120;
    return poll;
}

void burnInOffset(uint32_t nowUtc, int8_t& dx, int8_t& dy) {
    static const int8_t kX[4] = {0, 1, 1, 0};
    static const int8_t kY[4] = {0, 0, 1, 1};
    const uint8_t step = (uint8_t)((nowUtc / kBurnInStepSec) % 4);
    dx = kX[step];
    dy = kY[step];
}

void formatTemp(int16_t t, char* out) {
    if (t < -99) t = -99;
    if (t > 999) t = 999;
    if (t > 0 && t < 10) {
        snprintf(out, 5, "+%d", (int)t);
    } else {
        snprintf(out, 5, "%d", (int)t);
    }
}

bool tempUsesBigFont(const char* tempText) {
    return strlen(tempText) <= 2;
}
