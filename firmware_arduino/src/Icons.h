#pragma once
#include <U8g2lib.h>
#include "IconId.h"

// Draw a weather icon; size is 16 or 24 (pixels).
void drawIcon(U8G2& g, IconId id, int16_t x, int16_t y, uint8_t size);
