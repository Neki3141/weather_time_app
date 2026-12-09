#pragma once
#include "Layout.h"

// Option 2 in Pixel design.md: two places side by side.
class TwoPlaceLayout : public Layout {
public:
    void draw(U8G2& g, const Frame& f) override;

private:
    void drawColumn(U8G2& g, const PlaceView& v, int16_t colX, const Frame& f);
};
