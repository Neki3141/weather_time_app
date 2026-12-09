#pragma once
#include <U8g2lib.h>
#include "LocalTime.h"
#include "Place.h"

// What one place needs to be drawn.
struct PlaceView {
    const Place* place;
    LocalTime local;
    bool stale; // no successful poll for 30 min: show NO DATA instead of weather
};

// Everything a layout needs for one screen refresh.
struct Frame {
    PlaceView views[2]; // views[1] unused by OnePlaceLayout
    bool colon;         // blinking colon state
    int8_t dx, dy;      // burn-in shift
};

// A screen layout. draw() is called once per U8g2 page; it must only draw.
// All y values are glyph tops (the Renderer sets setFontPosTop()).
class Layout {
public:
    virtual ~Layout() {}
    virtual void draw(U8G2& g, const Frame& f) = 0;

protected:
    // "HH:MM" with fixed digit positions so the blinking colon never shifts the digits.
    static int16_t drawTime(U8G2& g, int16_t x, int16_t y, const LocalTime& t, bool colon);
    static int16_t timeWidth(U8G2& g);
    // Text followed by a small degree circle of radius r. Return the width.
    static int16_t drawDegreeText(U8G2& g, int16_t x, int16_t y, const char* text, uint8_t r);
    static int16_t degreeTextWidth(U8G2& g, const char* text, uint8_t r);
};
