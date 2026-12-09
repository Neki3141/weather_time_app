#pragma once
#include <stdint.h>

// OLED burn-in protection: shift the whole picture by 1 px in a slow square.
class BurnIn {
public:
    static const uint32_t kStepSec = 180;
    // (0,0) -> (1,0) -> (1,1) -> (0,1), one step every kStepSec.
    static void offset(uint32_t nowUtc, int8_t& dx, int8_t& dy);
};
