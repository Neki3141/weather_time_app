#pragma once
#include "Layout.h"

// Option 1 in Pixel design.md: one place, full screen.
class OnePlaceLayout : public Layout {
public:
    void draw(U8G2& g, const Frame& f) override;

private:
    void drawDetails(U8G2& g, const Place& p, int16_t minX, int16_t right, int16_t y);
};
