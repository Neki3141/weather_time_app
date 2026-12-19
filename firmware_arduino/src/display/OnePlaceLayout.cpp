#include "OnePlaceLayout.h"
#include <stdio.h>
#include "Icons.h"
#include "weather/Weather.h"

// Option 1 geometry. All y values are glyph tops (setFontPosTop()). The lowest row used is 62
// (the 6x10 "." sits a row below the letters), leaving row 63 for the 1 px burn-in shift down.
namespace {
const int16_t kRight = Layout::kScreenW - 1;  // rightmost pixel column

const int16_t kHeaderY = 2;                // city (left) and date (right)
const int16_t kHeaderRuleY = 13;
const int16_t kTimeY = 16;                 // hero time, logisoso32

const int16_t kIconMargin = 3;             // icon to the right screen edge
const int16_t kIconX = Layout::kScreenW - Icons::kLarge - kIconMargin;  // 101, right of the time
const int16_t kIconY = kTimeY;
const int16_t kIconCenterX = kIconX + Icons::kLarge / 2;
const int16_t kTempY = kIconY + Icons::kLarge + 2;  // temperature centred under the icon

const int16_t kFooterRuleY = 51;
const int16_t kFooterY = kFooterRuleY + 3;  // status + details; the low "." ends on row 62
const int16_t kDetailsGap = 6;              // min space between status and details
} // namespace


void OnePlaceLayout::draw(U8G2& g, const Frame& f) {
    const PlaceView& v = f.views[0];
    const Place& p = *v.place;
    const int16_t dx = f.dx, dy = f.dy;
    char buf[12];

    // Header: city left, date right, line under them.
    g.setFont(u8g2_font_6x10_tr);
    g.drawStr(dx, dy + kHeaderY, p.city());
    v.local.formatDate(buf);
    g.drawStr(dx + kRight - g.getStrWidth(buf), dy + kHeaderY, buf);
    g.drawHLine(dx, dy + kHeaderRuleY, kScreenW);

    // Hero time.
    g.setFont(u8g2_font_logisoso32_tn);
    drawTime(g, dx, dy + kTimeY, v.local);

    // Icon + temperature under it.
    Icons::draw(g, v.stale ? IconId::Unknown : Weather::icon(p.icon(), p.status()),
                dx + kIconX, dy + kIconY, Icons::kLarge);
    g.setFont(u8g2_font_6x10_tr);
    if (!v.stale) {
        Weather::formatTemp(p.temp(), buf);
        const int16_t w = degreeTextWidth(g, buf, kDegreeR) + g.getStrWidth("C");
        const int16_t x = dx + kIconCenterX - w / 2;
        const int16_t after = drawDegreeText(g, x, dy + kTempY, buf, kDegreeR);
        g.drawStr(x + after, dy + kTempY, "C");
    }

    // Footer: line, then status left and details right.
    g.drawHLine(dx, dy + kFooterRuleY, kScreenW);
    const char* status = v.stale ? kNoData : p.status();
    g.drawStr(dx, dy + kFooterY, status);
    if (!v.stale) drawDetails(g, p, dx + g.getStrWidth(status) + kDetailsGap, dx + kRight, dy + kFooterY);
}

// "H 9° L 3°  HUM 82%" right-aligned at `right`. Falls back to shorter forms so it
// never runs into the status text that ends before `minX`.
void OnePlaceLayout::drawDetails(U8G2& g, const Place& p, int16_t minX, int16_t right, int16_t y) {
    char hi[8], lo[8], hum[12];
    snprintf(hi, sizeof hi, "H %d", (int)p.hi());
    snprintf(lo, sizeof lo, " L %d", (int)p.lo());

    for (uint8_t form = 0; form < 3; ++form) {
        if (form == 0) snprintf(hum, sizeof hum, "  HUM %u%%", (unsigned)p.hum());
        if (form == 1) snprintf(hum, sizeof hum, " %u%%", (unsigned)p.hum());
        if (form == 2) hum[0] = '\0';
        const int16_t w = degreeTextWidth(g, hi, kDegreeR) + degreeTextWidth(g, lo, kDegreeR) + g.getStrWidth(hum);
        int16_t x = right - w;
        if (x < minX) continue;
        x += drawDegreeText(g, x, y, hi, kDegreeR);
        x += drawDegreeText(g, x, y, lo, kDegreeR);
        g.drawStr(x, y, hum);
        return;
    }
    // Nothing fits: the status text wins.
}
