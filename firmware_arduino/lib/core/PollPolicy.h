#pragma once
#include <stdint.h>

// When to poll next and whether the shown weather is too old.
class PollPolicy {
public:
    static const uint32_t kStaleAfterMs = 1800000UL; // 30 min

    void onSuccess(uint32_t millisNow);
    void onFailure();

    bool hasData() const { return hasData_; }
    uint8_t failures() const { return failures_; }

    // Seconds until the next poll. A failed poll can block ~10 s inside WiFiNINA's connect,
    // so repeated failures back off: 0-1 failures -> poll, 2 -> max(poll, 120),
    // 3+ -> max(poll, 300). Before the first success: 10 s.
    uint16_t nextDelaySec(uint16_t poll) const;

    // True once 30 min pass without a success; stays true until the next success
    // (so a millis() wrap can't make old weather look fresh).
    bool isStale(uint32_t millisNow);

private:
    uint32_t lastOkMillis_ = 0;
    uint8_t failures_ = 0;
    bool hasData_ = false;
    bool stale_ = false;
};
