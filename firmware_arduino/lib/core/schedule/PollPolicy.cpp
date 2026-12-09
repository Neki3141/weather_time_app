#include "schedule/PollPolicy.h"

void PollPolicy::onSuccess(uint32_t millisNow) {
    lastOkMillis_ = millisNow;
    failures_ = 0;
    hasData_ = true;
    stale_ = false;
}

void PollPolicy::onFailure() {
    if (failures_ < 255) ++failures_;
}

uint16_t PollPolicy::nextDelaySec(uint16_t poll) const {
    if (!hasData_) return 10;
    if (failures_ >= 3) return poll > 300 ? poll : 300;
    if (failures_ == 2) return poll > 120 ? poll : 120;
    return poll;
}

bool PollPolicy::isStale(uint32_t millisNow) {
    if (!stale_ && (uint32_t)(millisNow - lastOkMillis_) >= kStaleAfterMs) stale_ = true;
    return stale_;
}
