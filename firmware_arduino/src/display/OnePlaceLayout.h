#pragma once
#include "Layout.h"

/**
 * @brief Option 1 in Pixel design.md: one place, full screen (big time, icon, details footer).
 */
class OnePlaceLayout : public Layout {
public:
    /**
     * @brief Draws f.views[0] full screen.
     * @param g Display to draw on.
     * @param f Frame data; f.views[1] is ignored.
     */
    void draw(U8G2& g, const Frame& f) override;

private:
    /**
     * @brief Draws "H 9° L 3°  HUM 82%" right-aligned in the footer.
     * @param g     Display to draw on.
     * @param p     Place whose high, low and humidity are shown.
     * @param minX  Leftmost x the text may start at (just after the status text).
     * @param right Right edge in pixels.
     * @param y     Glyph top in pixels.
     * @note Falls back to " 82%" and then to no humidity when space is short; draws nothing
     *       if even that doesn't fit, so the status text always wins.
     */
    void drawDetails(U8G2& g, const Place& p, int16_t minX, int16_t right, int16_t y);
};
