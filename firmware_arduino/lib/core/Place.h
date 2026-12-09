#pragma once
#include <stdint.h>

// One place as sent by the server (contract v1). Strings are truncated to fit.
class Place {
public:
    Place();
    Place(const char* city, int32_t tz, int16_t temp, int16_t hi, int16_t lo, uint8_t hum,
          const char* icon, const char* status);

    const char* city() const { return city_; }     // <= 10 chars
    int32_t tz() const { return tz_; }             // UTC offset in seconds, DST included
    int16_t temp() const { return temp_; }         // degrees C
    int16_t hi() const { return hi_; }
    int16_t lo() const { return lo_; }
    uint8_t hum() const { return hum_; }           // %
    const char* icon() const { return icon_; }     // OpenWeatherMap icon id, e.g. "04d"
    const char* status() const { return status_; } // <= 8 chars, e.g. "P.CLOUDY"

private:
    char city_[11];
    int32_t tz_;
    int16_t temp_, hi_, lo_;
    uint8_t hum_;
    char icon_[4];
    char status_[9];
};
