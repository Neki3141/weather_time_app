#pragma once
#include <U8g2lib.h>
#include "Weather.h"

// Weather icon bitmaps (generated into IconData.h by tools/gen_icons.py).
class Icons {
public:
    // size is 16 or 24 pixels.
    static void draw(U8G2& g, IconId id, int16_t x, int16_t y, uint8_t size);
};
