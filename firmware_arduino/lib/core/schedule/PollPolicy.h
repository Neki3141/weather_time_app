#pragma once
#include <stdint.h>

/**
 * @brief Decides when to poll next and whether the shown weather is too old.
 */
class PollPolicy {
public:
    static const uint32_t kStaleAfterMs = 1800000UL;  /**< 30 min without a successful poll marks data stale. */

    /**
     * @brief Records a successful poll.
     * @param millisNow millis() at the success.
     * @note Resets the failure count and clears the stale state.
     */
    void onSuccess(uint32_t millisNow);

    /** @brief Records a failed poll (the count saturates at 255). */
    void onFailure();

    /** @brief Tells whether any poll has ever succeeded. @return true after the first onSuccess(). */
    bool hasData() const { return hasData_; }
    /** @brief Returns the number of failed polls since the last success. @return 0..255. */
    uint8_t failures() const { return failures_; }

    /**
     * @brief Returns how long to wait before the next poll.
     * @param poll The server's requested interval in seconds (DisplayData::poll()).
     * @return Seconds: 10 before the first success; otherwise poll after 0-1 failures,
     *         max(poll, 120) after 2, max(poll, 300) after 3 or more.
     * @note The backoff exists because a failed poll can block ~10 s inside WiFiNINA's connect.
     */
    uint16_t nextDelaySec(uint16_t poll) const;

    /**
     * @brief Tells whether the weather is too old to show.
     * @param millisNow Current millis().
     * @return true once kStaleAfterMs pass without a success.
     * @note Not const: the stale state latches and stays true until the next onSuccess(),
     *       so a millis() wrap can't make old weather look fresh. Call it regularly.
     */
    bool isStale(uint32_t millisNow);

private:
    uint32_t lastOkMillis_ = 0;  /**< millis() at the last success. */
    uint8_t failures_ = 0;       /**< Failed polls since the last success, saturating at 255. */
    bool hasData_ = false;       /**< True after the first success. */
    bool stale_ = false;         /**< Latched stale flag, cleared by onSuccess(). */
};
