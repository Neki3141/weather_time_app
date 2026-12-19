#pragma once
#include <stdint.h>

/**
 * @brief Decides when to poll next and whether the shown weather is too old.
 */
class PollPolicy {
public:
    static const uint32_t kStaleAfterMs = 30UL * 60 * 1000;  /**< 30 min without a successful poll marks data stale. */
    static const uint16_t kNoDataRetrySec = 10;    /**< Poll interval until the first success. */
    static const uint8_t kSlowFailures = 2;        /**< Failures in a row before backing off. */
    static const uint16_t kSlowRetrySec = 120;     /**< Minimum interval after kSlowFailures failures. */
    static const uint8_t kSlowerFailures = 3;      /**< Failures in a row before backing off further. */
    static const uint16_t kSlowerRetrySec = 300;   /**< Minimum interval after kSlowerFailures or more. */
    static const uint8_t kMaxFailures = 255;       /**< The failure count saturates here (uint8_t max). */

    /**
     * @brief Records a successful poll.
     * @param millisNow millis() at the success.
     * @note Resets the failure count and clears the stale state.
     */
    void onSuccess(uint32_t millisNow);

    /** @brief Records a failed poll (the count saturates at kMaxFailures). */
    void onFailure();

    /** @brief Tells whether any poll has ever succeeded. @return true after the first onSuccess(). */
    bool hasData() const { return hasData_; }
    /** @brief Returns the number of failed polls since the last success. @return 0..kMaxFailures. */
    uint8_t failures() const { return failures_; }

    /**
     * @brief Returns how long to wait before the next poll.
     * @param poll The server's requested interval in seconds (DisplayData::poll()).
     * @return Seconds: kNoDataRetrySec before the first success; otherwise poll, raised to at
     *         least kSlowRetrySec after kSlowFailures failures and kSlowerRetrySec after
     *         kSlowerFailures or more.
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
    uint8_t failures_ = 0;       /**< Failed polls since the last success, saturating at kMaxFailures. */
    bool hasData_ = false;       /**< True after the first success. */
    bool stale_ = false;         /**< Latched stale flag, cleared by onSuccess(). */
};
