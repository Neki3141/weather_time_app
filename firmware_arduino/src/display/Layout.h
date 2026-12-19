#pragma once
#include <U8g2lib.h>
#include "clock/LocalTime.h"
#include "contract/Place.h"

/**
 * @brief What one place needs to be drawn.
 */
struct PlaceView {
    const Place* place;  /**< The place; not owned, must outlive the view. */
    LocalTime local;     /**< The place's local time for this frame. */
    bool stale;          /**< No successful poll for 30 min: show NO DATA instead of weather. */
};

/**
 * @brief Everything a layout needs for one screen refresh.
 */
struct Frame {
    PlaceView views[2];  /**< Places to draw; views[1] is unused by OnePlaceLayout. */
    int8_t dx, dy;       /**< Burn-in shift in pixels, 0 or 1 each (see BurnIn). */
};

/**
 * @brief A screen layout.
 * @note draw() is called once per U8g2 page, so it must only draw, with no side effects.
 * @note All y values are glyph tops (the Renderer sets setFontPosTop()).
 */
class Layout {
public:
    static const int16_t kScreenW = 128;  /**< Display width in pixels. */
    static const int16_t kScreenH = 64;   /**< Display height in pixels. */

    virtual ~Layout() {}

    /**
     * @brief Draws the whole screen for one frame.
     * @param g Display to draw on.
     * @param f Data for this frame.
     */
    virtual void draw(U8G2& g, const Frame& f) = 0;

protected:
    static const uint8_t kDegreeR = 1;       /**< Degree-circle radius next to 6x10 text. */
    static constexpr const char* kNoData = "NO DATA";  /**< Status shown when the data is stale. */

    /**
     * @brief Draws "HH:MM" in the current font.
     * @param g     Display to draw on.
     * @param x     Left edge in pixels.
     * @param y     Glyph top in pixels.
     * @param t     Time to show.
     * @return Width drawn in pixels (same as timeWidth()).
     */
    static int16_t drawTime(U8G2& g, int16_t x, int16_t y, const LocalTime& t);

    /**
     * @brief Returns the width drawTime() uses in the current font.
     * @param g Display whose current font is measured.
     * @return Width in pixels.
     */
    static int16_t timeWidth(U8G2& g);

    /**
     * @brief Draws text followed by a small degree circle.
     * @param g    Display to draw on.
     * @param x    Left edge in pixels.
     * @param y    Glyph top in pixels.
     * @param text Text to draw, e.g. "23".
     * @param r    Circle radius in pixels.
     * @return Width drawn in pixels, including a 1 px gap on each side of the circle.
     */
    static int16_t drawDegreeText(U8G2& g, int16_t x, int16_t y, const char* text, uint8_t r);

    /**
     * @brief Returns the width drawDegreeText() would use, without drawing.
     * @param g    Display whose current font is measured.
     * @param text Text to measure.
     * @param r    Circle radius in pixels.
     * @return Width in pixels.
     */
    static int16_t degreeTextWidth(U8G2& g, const char* text, uint8_t r);
};
