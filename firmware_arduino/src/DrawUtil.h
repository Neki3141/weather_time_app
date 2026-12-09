#pragma once
#include <U8g2lib.h>

// Small drawing helpers shared by the layouts. All y values are glyph tops
// (callers use setFontPosTop()).

// Draws "HH:MM" with fixed digit positions so the blinking colon never shifts the digits.
// Returns the drawn width.
int16_t drawTime(U8G2& g, int16_t x, int16_t y, uint8_t hour, uint8_t minute, bool colon);
int16_t timeWidth(U8G2& g);

// Text followed by a small degree circle. Returns width (text + degree).
int16_t drawDegreeText(U8G2& g, int16_t x, int16_t y, const char* text, uint8_t r);
int16_t degreeTextWidth(U8G2& g, const char* text, uint8_t r);
