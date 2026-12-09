#pragma once
#include <U8g2lib.h>
#include "CivilTime.h"
#include "DisplayData.h"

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
class Layout {
public:
    virtual ~Layout() {}
    virtual void draw(U8G2& g, const Frame& f) = 0;
};
