#pragma once
#include "Layout.h"

/**
 * @brief Option 2 in Pixel design.md: two places side by side, split by a vertical line.
 */
class TwoPlaceLayout : public Layout {
public:
    /**
     * @brief Draws f.views[0] in the left column and f.views[1] in the right one.
     * @param g Display to draw on.
     * @param f Frame data; both views must point at valid places.
     */
    void draw(U8G2& g, const Frame& f) override;

private:
    /**
     * @brief Draws one 62 px column: city, date, inverted time bar, icon, temperature, status.
     * @param g    Display to draw on.
     * @param v    Place to draw.
     * @param colX Column's left edge before the burn-in shift (0 or 65).
     * @param f    Frame, for the colon state and burn-in shift.
     */
    void drawColumn(U8G2& g, const PlaceView& v, int16_t colX, const Frame& f);
};
