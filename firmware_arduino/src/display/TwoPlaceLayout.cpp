#include "TwoPlaceLayout.h"
#include "Icons.h"
#include "weather/Weather.h"

namespace {
const int16_t kBarW = 62;
const int16_t kBarH = 22;
} // namespace

void TwoPlaceLayout::draw(U8G2& g, const Frame& f) {
    g.drawVLine(f.dx + 63, f.dy + 0, 64);
    drawColumn(g, f.views[0], 0, f);
    drawColumn(g, f.views[1], 65, f);
}

void TwoPlaceLayout::drawColumn(U8G2& g, const PlaceView& v, int16_t colX, const Frame& f) {
    const Place& p = *v.place;
    const int16_t x = colX + f.dx;
    const int16_t dy = f.dy;
    char buf[12];

    // City (y 0) and this place's own date (y 8), yellow zone.
    g.setFont(u8g2_font_6x10_tr);
    g.drawStr(x + 1, dy + 0, p.city());
    v.local.formatDate(buf);
    g.drawStr(x + 1, dy + 8, buf);

    // Inverted time bar: white box, black digits, centred.
    g.drawBox(x, dy + 17, kBarW, kBarH);
    g.setDrawColor(0);
    g.setFont(u8g2_font_logisoso18_tn); // logisoso20 is 65 px wide: too wide for the 62 px bar
    drawTime(g, x + (kBarW - timeWidth(g)) / 2, dy + 18, v.local, f.colon);
    g.setDrawColor(1);

    // Icon + temperature (big font when it fits in 3 chars incl. degree).
    Icons::draw(g, v.stale ? IconId::Unknown : Weather::icon(p.icon(), p.status()), x + 1, dy + 40, 16);
    if (!v.stale) {
        Weather::formatTemp(p.temp(), buf);
        if (Weather::tempUsesBigFont(buf)) {
            g.setFont(u8g2_font_logisoso16_tn);
            drawDegreeText(g, x + 22, dy + 39, buf, 2); // 16 px tall: rows 39-54, clear of status at 56
        } else {
            g.setFont(u8g2_font_6x10_tr);
            drawDegreeText(g, x + 22, dy + 44, buf, 1);
        }
    }

    // Status (y 56, amended from 57).
    g.setFont(u8g2_font_6x10_tr);
    g.drawStr(x + 1, dy + 56, v.stale ? "NO DATA" : p.status());
}
