#pragma once
#include <U8g2lib.h>
#include "weather/Weather.h"

/**
 * @brief Draws weather icon bitmaps (generated into IconData.h by tools/gen_icons.py).
 */
class Icons {
public:
    static const uint8_t kSmall = 16;  /**< Side of the small icon in pixels. */
    static const uint8_t kLarge = 24;  /**< Side of the large icon in pixels. */

    /**
     * @brief Draws one icon.
     * @param g    Display to draw on.
     * @param id   Icon to draw; out-of-range values draw Unknown.
     * @param x    Left edge in pixels.
     * @param y    Top edge in pixels.
     * @param size kLarge for the 24×24 icon; any other value draws the 16×16 one.
     * @note Call inside a U8g2 page loop (firstPage()/nextPage()).
     */
    static void draw(U8G2& g, IconId id, int16_t x, int16_t y, uint8_t size);
};
