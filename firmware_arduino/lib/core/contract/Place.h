#pragma once
#include <stdint.h>

/**
 * @brief One place as sent by the server (contract v1).
 * @note Strings are copied into fixed buffers and silently truncated to fit.
 */
class Place {
public:
    /** @brief Creates an empty place: blank strings, all numbers 0. */
    Place();

    /**
     * @brief Creates a place from server values.
     * @param city   City name; truncated to 10 characters. nullptr is treated as "".
     * @param tz     UTC offset in seconds, DST included.
     * @param temp   Current temperature in °C.
     * @param hi     Today's high in °C.
     * @param lo     Today's low in °C.
     * @param hum    Relative humidity in %; values above 100 are clamped to 100.
     * @param icon   OpenWeatherMap icon id, e.g. "04d"; truncated to 3 characters.
     * @param status Short weather text, e.g. "P.CLOUDY"; truncated to 8 characters.
     */
    Place(const char* city, int32_t tz, int16_t temp, int16_t hi, int16_t lo, uint8_t hum,
          const char* icon, const char* status);

    /** @brief Returns the city name. @return At most 10 characters. */
    const char* city() const { return city_; }
    /** @brief Returns the UTC offset. @return Seconds, DST included. */
    int32_t tz() const { return tz_; }
    /** @brief Returns the current temperature. @return Degrees C. */
    int16_t temp() const { return temp_; }
    /** @brief Returns today's high. @return Degrees C. */
    int16_t hi() const { return hi_; }
    /** @brief Returns today's low. @return Degrees C. */
    int16_t lo() const { return lo_; }
    /** @brief Returns the relative humidity. @return Percent, 0..100. */
    uint8_t hum() const { return hum_; }
    /** @brief Returns the OpenWeatherMap icon id. @return e.g. "04d", at most 3 characters. */
    const char* icon() const { return icon_; }
    /** @brief Returns the short weather text. @return e.g. "P.CLOUDY", at most 8 characters. */
    const char* status() const { return status_; }

private:
    char city_[11];          /**< City name, 10 chars + NUL. */
    int32_t tz_;             /**< UTC offset in seconds. */
    int16_t temp_, hi_, lo_; /**< Current, high and low temperature in °C. */
    uint8_t hum_;            /**< Relative humidity, 0..100 %. */
    char icon_[4];           /**< OpenWeatherMap icon id, 3 chars + NUL. */
    char status_[9];         /**< Weather text, 8 chars + NUL. */
};
