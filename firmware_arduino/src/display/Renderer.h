#pragma once
#include "Layout.h"
#include "OnePlaceLayout.h"
#include "TwoPlaceLayout.h"

// Owns both layouts; a bool picks which one draws. Knows nothing about WiFi.
class Renderer {
public:
    explicit Renderer(U8G2& g);

    void setTwoPlaces(bool twoPlaces);
    bool twoPlaces() const;

    void splash(const char* msg);
    void draw(const Frame& f);

private:
    Layout& active();

    U8G2& g_;
    OnePlaceLayout onePlace_;
    TwoPlaceLayout twoPlace_;
    bool twoPlaces_ = false;
};
