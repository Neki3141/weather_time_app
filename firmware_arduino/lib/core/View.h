#pragma once
#include <stdint.h>
#include "DisplayData.h"
#include "IconId.h"

// Map an OpenWeatherMap icon id ("04d") to a bitmap id. `status` disambiguates 09x (drizzle/rain).
IconId iconFor(const char* code, const char* status);

// Local clock anchored to the last server time.
struct Clock {
    uint32_t baseUtc;
    uint32_t baseMillis;
    bool valid;
};
void clockSync(Clock& c, uint32_t utc, uint32_t millisNow);
uint32_t clockNow(const Clock& c, uint32_t millisNow); // wrap-safe for < 49.7 days since base
// Move the base forward by the whole seconds elapsed. Call at least every few days
// (main.cpp: hourly) so a long outage never lets millis() wrap past the base.
void clockRebase(Clock& c, uint32_t millisNow);

uint8_t effectiveLayout(const DisplayData& d);              // 2 only if layout == 2 && count == 2
uint8_t placeIndex(const DisplayData& d, uint32_t nowUtc);  // layout-1 rotation

static const uint32_t kStaleAfterMs = 1800000UL;            // 30 min
bool isStale(uint32_t lastOkMillis, uint32_t millisNow);
// Once stale, stay stale until the next successful poll (survives millis() wrap).
bool staleLatch(bool wasStale, uint32_t lastOkMillis, uint32_t millisNow);

// Seconds until the next poll after `failures` consecutive failed polls.
// A failed poll can block ~10 s inside WiFiNINA's connect, so repeated failures back off:
// 0-1 failures -> poll, 2 -> max(poll, 120), 3+ -> max(poll, 300). Before first data: 10 s.
uint16_t retryDelaySec(uint8_t failures, uint16_t poll, bool haveData);

static const uint32_t kBurnInStepSec = 180;
void burnInOffset(uint32_t nowUtc, int8_t& dx, int8_t& dy); // (0,0)->(1,0)->(1,1)->(0,1)

void formatTemp(int16_t t, char* out);          // number only, e.g. "+7", "23", "-12"; out >= 5 bytes
bool tempUsesBigFont(const char* tempText);     // strlen <= 2
