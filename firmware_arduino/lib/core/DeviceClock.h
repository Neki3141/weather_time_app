#pragma once
#include <stdint.h>

// Wall clock kept on the device: anchored to the last server time, advanced by millis().
class DeviceClock {
public:
    void sync(uint32_t utc, uint32_t millisNow);
    uint32_t now(uint32_t millisNow) const; // wrap-safe for < 49.7 days since the anchor
    // Move the anchor forward by the whole seconds elapsed. Call regularly (the app: hourly)
    // so a long outage never lets millis() wrap past the anchor.
    void rebase(uint32_t millisNow);
    bool valid() const { return valid_; }

private:
    uint32_t baseUtc_ = 0;
    uint32_t baseMillis_ = 0;
    bool valid_ = false;
};
