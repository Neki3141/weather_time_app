#pragma once
#include <stdint.h>

// A moment in a place's local time (24 h clock).
class LocalTime {
public:
    // Unix time (seconds, UTC) shifted by a UTC offset in seconds.
    static LocalTime fromUtc(uint32_t utc, int32_t tzOffsetSec);

    uint16_t year() const { return year_; }
    uint8_t month() const { return month_; }     // 1-12
    uint8_t day() const { return day_; }         // 1-31
    uint8_t weekday() const { return weekday_; } // 0 = SUN
    uint8_t hour() const { return hour_; }
    uint8_t minute() const { return minute_; }
    uint8_t second() const { return second_; }

    const char* weekdayName() const; // "SUN".."SAT"
    const char* monthName() const;   // "JAN".."DEC"

    void formatDate(char* out) const;             // "WED 09 DEC"; out >= 11 bytes
    void formatHHMM(bool colon, char* out) const; // "14:32" / "14 32"; out >= 6 bytes

private:
    uint16_t year_ = 1970;
    uint8_t month_ = 1, day_ = 1, weekday_ = 4, hour_ = 0, minute_ = 0, second_ = 0;
};
