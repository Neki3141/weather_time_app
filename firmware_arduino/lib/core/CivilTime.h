#pragma once
#include <stdint.h>

// Broken-down local time. weekday: 0 = SUN .. 6 = SAT.
struct LocalTime {
    uint16_t year;
    uint8_t month;   // 1-12
    uint8_t day;     // 1-31
    uint8_t weekday; // 0 = SUN
    uint8_t hour;
    uint8_t minute;
    uint8_t second;
};

// Convert Unix time (seconds, UTC) plus an offset in seconds to local time.
LocalTime toLocal(uint32_t utc, int32_t tzOffsetSec);

const char* weekdayName(uint8_t weekday); // "SUN".."SAT"
const char* monthName(uint8_t month);     // "JAN".."DEC" (1-based)

// "WED 09 DEC"; out must hold >= 11 bytes.
void formatDate(const LocalTime& t, char* out);

// "14:32" (colon) or "14 32" (no colon); out must hold >= 6 bytes.
void formatHHMM(const LocalTime& t, bool colon, char* out);
