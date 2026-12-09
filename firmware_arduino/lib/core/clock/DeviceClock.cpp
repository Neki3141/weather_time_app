#include "clock/DeviceClock.h"

void DeviceClock::sync(uint32_t utc, uint32_t millisNow) {
    baseUtc_ = utc;
    baseMillis_ = millisNow;
    valid_ = true;
}

uint32_t DeviceClock::now(uint32_t millisNow) const {
    return baseUtc_ + (uint32_t)(millisNow - baseMillis_) / 1000UL;
}

void DeviceClock::rebase(uint32_t millisNow) {
    const uint32_t secs = (uint32_t)(millisNow - baseMillis_) / 1000UL;
    baseUtc_ += secs;
    baseMillis_ += secs * 1000UL;
}
