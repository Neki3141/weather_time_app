#pragma once
#include <stdint.h>

// One place as sent by the server (contract v1). Strings are always NUL-terminated.
struct Place {
    char city[11];   // <= 10 chars
    int32_t tz;      // UTC offset in seconds, DST included
    int16_t temp, hi, lo; // integer degrees C
    uint8_t hum;     // %
    char icon[4];    // OpenWeatherMap icon id, e.g. "04d"
    char status[9];  // <= 8 chars, e.g. "P.CLOUDY"
};

struct DisplayData {
    uint8_t layout;  // 1 or 2 as requested by the server
    uint8_t rotate;  // seconds per place in layout 1 (3-60)
    uint16_t poll;   // seconds until next poll (10-600)
    uint32_t utc;    // server Unix time at response
    uint8_t count;   // 1 or 2
    Place places[2];
};
