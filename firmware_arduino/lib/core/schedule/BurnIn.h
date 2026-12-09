#pragma once
#include <stdint.h>

/**
 * @brief OLED burn-in protection: shifts the whole picture by 1 px in a slow square.
 */
class BurnIn {
public:
    static const uint32_t kStepSec = 180;  /**< Seconds spent at each of the 4 offsets. */

    /**
     * @brief Returns the pixel shift for the given moment.
     * @param nowUtc Current Unix time in seconds.
     * @param dx     Receives the horizontal shift, 0 or 1 px.
     * @param dy     Receives the vertical shift, 0 or 1 px.
     * @note Cycles (0,0) -> (1,0) -> (1,1) -> (0,1), one step every kStepSec, so a full
     *       loop takes 4 * kStepSec seconds. Layouts must leave 1 px spare on the right and bottom.
     */
    static void offset(uint32_t nowUtc, int8_t& dx, int8_t& dy);
};
