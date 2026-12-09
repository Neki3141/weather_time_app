#pragma once
#include <stdint.h>

/**
 * @brief A moment in a place's local time, as calendar date and 24 h clock.
 */
class LocalTime {
public:
    /**
     * @brief Converts Unix time to local date and time.
     * @param utc         Unix time in seconds (UTC).
     * @param tzOffsetSec UTC offset in seconds, DST included (e.g. 3600 for CET, -18000 for EST).
     * @return The local date and time.
     */
    static LocalTime fromUtc(uint32_t utc, int32_t tzOffsetSec);

    /** @brief Returns the year. @return Full year, e.g. 2026. */
    uint16_t year() const { return year_; }
    /** @brief Returns the month. @return 1..12. */
    uint8_t month() const { return month_; }
    /** @brief Returns the day of the month. @return 1..31. */
    uint8_t day() const { return day_; }
    /** @brief Returns the day of the week. @return 0..6, 0 = Sunday. */
    uint8_t weekday() const { return weekday_; }
    /** @brief Returns the hour. @return 0..23. */
    uint8_t hour() const { return hour_; }
    /** @brief Returns the minute. @return 0..59. */
    uint8_t minute() const { return minute_; }
    /** @brief Returns the second. @return 0..59. */
    uint8_t second() const { return second_; }

    /** @brief Returns the weekday's short name. @return "SUN".."SAT" (static string). */
    const char* weekdayName() const;
    /** @brief Returns the month's short name. @return "JAN".."DEC" (static string). */
    const char* monthName() const;

    /**
     * @brief Writes the date as text, e.g. "WED 09 DEC".
     * @param out Buffer of at least 11 bytes; receives a NUL-terminated string.
     */
    void formatDate(char* out) const;

    /**
     * @brief Writes the time as "HH:MM", or "HH MM" for the blink-off phase.
     * @param colon true for ':' between hours and minutes, false for a space.
     * @param out   Buffer of at least 6 bytes; receives a NUL-terminated string.
     */
    void formatHHMM(bool colon, char* out) const;

private:
    uint16_t year_ = 1970;  /**< Full year. */
    /** @brief Month 1..12, day 1..31, weekday 0..6 (0 = SUN), hour, minute, second; default is 1970-01-01 00:00:00 (a Thursday). */
    uint8_t month_ = 1, day_ = 1, weekday_ = 4, hour_ = 0, minute_ = 0, second_ = 0;
};
