#include "schedule/PollPolicy.h"

namespace {
uint16_t atLeast(uint16_t v, uint16_t min) { return v > min ? v : min; }
} // namespace

void PollPolicy::onSuccess(uint32_t millisNow) {
    lastOkMillis_ = millisNow;
    failures_ = 0;
    hasData_ = true;
    stale_ = false;
}

void PollPolicy::onFailure() {
    if (failures_ < kMaxFailures) ++failures_;
}

uint16_t PollPolicy::nextDelaySec(uint16_t poll) const {
    if (!hasData_) return kNoDataRetrySec;
    if (failures_ >= kSlowerFailures) return atLeast(poll, kSlowerRetrySec);
    if (failures_ >= kSlowFailures) return atLeast(poll, kSlowRetrySec);
    return poll;
}

bool PollPolicy::isStale(uint32_t millisNow) {
    if (!stale_ && (uint32_t)(millisNow - lastOkMillis_) >= kStaleAfterMs) stale_ = true;
    return stale_;
}
