#pragma once
#include <stdint.h>

/**
 * @brief Wall clock kept on the device: anchored to the last server time, advanced by millis().
 */
class DeviceClock {
public:
    /**
     * @brief Anchors the clock to a server time.
     * @param utc       Server Unix time in seconds.
     * @param millisNow millis() at the moment utc was received.
     */
    void sync(uint32_t utc, uint32_t millisNow);

    /**
     * @brief Returns the current Unix time in seconds.
     * @param millisNow Current millis().
     * @return Anchor time plus whole seconds elapsed since the anchor.
     * @note Wrap-safe as long as less than 49.7 days pass since the anchor; call rebase() regularly.
     * @note Before the first sync() this counts from Unix time 0; check valid() first.
     */
    uint32_t now(uint32_t millisNow) const;

    /**
     * @brief Moves the anchor forward by the whole seconds elapsed, keeping the same time.
     * @param millisNow Current millis().
     * @note Call regularly (the app does it hourly) so a long server outage never lets
     *       millis() wrap past the anchor.
     */
    void rebase(uint32_t millisNow);

    /**
     * @brief Tells whether sync() has been called at least once.
     * @return true once the clock has a server time.
     */
    bool valid() const { return valid_; }

private:
    uint32_t baseUtc_ = 0;     /**< Unix time (s) at the anchor. */
    uint32_t baseMillis_ = 0;  /**< millis() at the anchor. */
    bool valid_ = false;       /**< True after the first sync(). */
};
