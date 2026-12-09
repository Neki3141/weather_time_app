#pragma once
#include <stdint.h>
#include "Place.h"

// Everything the server sends (contract v1), already clamped.
class DisplayData {
public:
    // Parse a JSON body. Returns false and leaves this object unchanged on any error.
    bool parse(const char* json);

    uint8_t requestedLayout() const { return layout_; } // 1 or 2, as the server asked
    uint8_t rotate() const { return rotate_; }          // seconds per place in layout 1 (3-60)
    uint16_t poll() const { return poll_; }             // seconds until next poll (10-600)
    uint32_t utc() const { return utc_; }               // server Unix time
    uint8_t count() const { return count_; }            // 0 (no data yet), 1 or 2
    const Place& place(uint8_t i) const { return places_[i < 2 ? i : 0]; }

    // Layout 2 is only used when it was asked for and there are two places.
    bool twoPlaces() const { return layout_ == 2 && count_ == 2; }
    // Which place layout 1 shows at this moment (rotates every rotate() seconds).
    uint8_t placeIndex(uint32_t nowUtc) const;

private:
    uint8_t layout_ = 1;
    uint8_t rotate_ = 8;
    uint16_t poll_ = 60;
    uint32_t utc_ = 0;
    uint8_t count_ = 0;
    Place places_[2];
};
