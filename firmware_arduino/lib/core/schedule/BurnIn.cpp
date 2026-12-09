#include "schedule/BurnIn.h"

void BurnIn::offset(uint32_t nowUtc, int8_t& dx, int8_t& dy) {
    static const int8_t kX[4] = {0, 1, 1, 0};
    static const int8_t kY[4] = {0, 0, 1, 1};
    const uint8_t step = (uint8_t)((nowUtc / kStepSec) % 4);
    dx = kX[step];
    dy = kY[step];
}
