#pragma once
#include "Layout.h"
#include "OnePlaceLayout.h"
#include "TwoPlaceLayout.h"

/**
 * @brief Owns both layouts and draws with the selected one. Knows nothing about WiFi.
 */
class Renderer {
public:
    /**
     * @brief Creates a renderer for a display.
     * @param g Display to draw on; kept by reference, so it must outlive the renderer.
     */
    explicit Renderer(U8G2& g);

    /**
     * @brief Picks the layout used by draw().
     * @param twoPlaces true for TwoPlaceLayout, false for OnePlaceLayout.
     */
    void setTwoPlaces(bool twoPlaces);

    /** @brief Tells which layout is selected. @return true for TwoPlaceLayout. */
    bool twoPlaces() const;

    /**
     * @brief Clears the screen and shows one centred line of text, e.g. "WIFI...".
     * @param msg Text to show; at most about 21 characters fit in the 6x10 font.
     * @note Draws immediately (runs the full U8g2 page loop).
     */
    void splash(const char* msg);

    /**
     * @brief Draws one frame with the selected layout.
     * @param f Frame data.
     * @note Draws immediately (runs the full U8g2 page loop); sets top-aligned, transparent font mode.
     */
    void draw(const Frame& f);

private:
    /** @brief Returns the layout picked by setTwoPlaces(). @return The active layout. */
    Layout& active();

    U8G2& g_;                  /**< Display, not owned. */
    OnePlaceLayout onePlace_;  /**< Option 1 layout. */
    TwoPlaceLayout twoPlace_;  /**< Option 2 layout. */
    bool twoPlaces_ = false;   /**< true selects twoPlace_. */
};
