#pragma once
#include <stdint.h>
#include "contract/Place.h"

/**
 * @brief Everything the server sends (contract v1), already clamped to safe ranges.
 */
class DisplayData {
public:
    /**
     * @brief Parses a GET /api/display JSON body.
     * @param json NUL-terminated JSON text.
     * @return true on success; false if the JSON is invalid, "v" is not 1, "utc" is missing,
     *         not an unsigned integer or earlier than 2020-09-13, or "places" is missing or empty.
     * @note On failure this object is left unchanged, so the last good data stays on screen.
     * @note Out-of-range values are clamped, not rejected: rotate to 3..60, poll to 10..600,
     *       hum to 0..100; any layout other than 2 becomes 1; places beyond the second are ignored.
     */
    bool parse(const char* json);

    /** @brief Returns the layout the server asked for. @return 1 or 2. */
    uint8_t requestedLayout() const { return layout_; }
    /** @brief Returns how long layout 1 shows each place. @return Seconds, 3..60. */
    uint8_t rotate() const { return rotate_; }
    /**
     * @brief Returns the poll interval the server asked for.
     * @return Seconds, 10..600.
     * @note PollPolicy may wait longer after failures.
     */
    uint16_t poll() const { return poll_; }
    /** @brief Returns the server's Unix time at the moment of the response. @return Seconds. */
    uint32_t utc() const { return utc_; }
    /** @brief Returns how many places are stored. @return 0 (no data yet), 1 or 2. */
    uint8_t count() const { return count_; }

    /**
     * @brief Returns one place.
     * @param i Place index, 0 or 1.
     * @return The place; any index above 1 returns place 0.
     * @note Check count() first: unused slots hold an empty default Place.
     */
    const Place& place(uint8_t i) const { return places_[i < 2 ? i : 0]; }

    /**
     * @brief Tells whether layout 2 should be used.
     * @return true only when the server asked for layout 2 and sent two places.
     */
    bool twoPlaces() const { return layout_ == 2 && count_ == 2; }

    /**
     * @brief Returns which place layout 1 shows at this moment.
     * @param nowUtc Current Unix time in seconds.
     * @return 0 or 1, switching every rotate() seconds; always 0 with fewer than 2 places.
     */
    uint8_t placeIndex(uint32_t nowUtc) const;

private:
    uint8_t layout_ = 1;   /**< Requested layout, 1 or 2. */
    uint8_t rotate_ = 8;   /**< Seconds per place in layout 1. */
    uint16_t poll_ = 60;   /**< Requested poll interval in seconds. */
    uint32_t utc_ = 0;     /**< Server Unix time from the last parse. */
    uint8_t count_ = 0;    /**< Number of valid entries in places_. */
    Place places_[2];      /**< The places, in server order. */
};
