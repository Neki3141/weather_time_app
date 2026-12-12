#include "TwoPlaceLayout.h"
#include "Icons.h"
#include "weather/Weather.h"

// Option 2 geometry. Columns: [0..61] gap [63 divider] gap [65..126]; x 127 is spare for the
// 1 px sideways burn-in shift. All y values are glyph tops (setFontPosTop()).
namespace {
const int16_t kColW = 62;                  // column width
const int16_t kDividerX = kColW + 1;       // 1 px gap, then the divider
const int16_t kCol2X = kDividerX + 2;      // 1 px gap after the divider
const int16_t kPad = 1;                    // text inset from the column edge

// Yellow zone (rows 0-15): sideways shift only, it has no spare row to move down into.
const int16_t kCityY = 0;
const int16_t kDateY = 8;                  // 6x10 caps are 7 rows tall + 1 blank row

// Blue zone: shifted sideways and down. The lowest pixel is row 59 (60 shifted).
const int16_t kTimeY = 20;                 // logisoso18 digits fill rows 21-39
const int16_t kRuleY = 42;                 // separator line between time and weather
const int16_t kRuleInset = 2;              // separator is shorter than the column on each side
const int16_t kWeatherY = 44;              // top of the icon and of the temperature
const int16_t kIconGap = 3;                // between the icon and the text beside it
const int16_t kTextX = kPad + Icons::kSmall + kIconGap;
const int16_t kStatusY = kWeatherY + 9;    // one 6x10 temperature line + 1 blank row
} // namespace

void TwoPlaceLayout::draw(U8G2& g, const Frame& f) {
    g.drawVLine(f.dx + kDividerX, 0, kScreenH);
    drawColumn(g, f.views[0], 0, f);
    drawColumn(g, f.views[1], kCol2X, f);
}

void TwoPlaceLayout::drawColumn(U8G2& g, const PlaceView& v, int16_t colX, const Frame& f) {
    const Place& p = *v.place;
    const int16_t x = colX + f.dx;
    const int16_t dy = f.dy; // blue zone only
    char buf[12];

    // City and this place's own date.
    g.setFont(u8g2_font_6x10_tr);
    g.drawStr(x + kPad, kCityY, p.city());
    v.local.formatDate(buf);
    g.drawStr(x + kPad, kDateY, buf);

    // Time, white on black and centred. Not inverted: a white bar lit 24/7 burns in.
    g.setFont(u8g2_font_logisoso18_tn); // logisoso20 is 65 px wide: too wide for the column
    drawTime(g, x + (kColW - timeWidth(g)) / 2, dy + kTimeY, v.local);

    g.drawHLine(x + kRuleInset, dy + kRuleY, kColW - 2 * kRuleInset);

    // Icon, with temperature and status stacked beside it.
    Icons::draw(g, v.stale ? IconId::Unknown : Weather::icon(p.icon(), p.status()),
                x + kPad, dy + kWeatherY, Icons::kSmall);
    if (!v.stale) {
        Weather::formatTemp(p.temp(), buf);
        g.setFont(u8g2_font_6x10_tr);
        drawDegreeText(g, x + kTextX, dy + kWeatherY, buf, kDegreeR);
    }
    g.setFont(u8g2_font_5x7_tr); // 8-char status is 40 px: fits beside the icon
    g.drawStr(x + kTextX, dy + kStatusY, v.stale ? kNoData : p.status());
}
