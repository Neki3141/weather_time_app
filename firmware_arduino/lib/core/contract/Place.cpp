#include "contract/Place.h"
#include <stddef.h>

namespace {

void copyBounded(char* dst, size_t cap, const char* src) {
    size_t i = 0;
    if (src) {
        for (; i + 1 < cap && src[i] != '\0'; ++i) dst[i] = src[i];
    }
    dst[i] = '\0';
}

} // namespace

Place::Place() : Place("", 0, 0, 0, 0, 0, "", "") {}

Place::Place(const char* city, int32_t tz, int16_t temp, int16_t hi, int16_t lo, uint8_t hum,
             const char* icon, const char* status)
    : tz_(tz), temp_(temp), hi_(hi), lo_(lo), hum_(hum > 100 ? 100 : hum) {
    copyBounded(city_, sizeof city_, city);
    copyBounded(icon_, sizeof icon_, icon);
    copyBounded(status_, sizeof status_, status);
}
