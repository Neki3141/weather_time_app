#include "OnePlaceLayout.h"
#include <stdio.h>
#include "Icons.h"
#include "weather/Weather.h"

void OnePlaceLayout::draw(U8G2& g, const Frame& f) {
    const PlaceView& v = f.views[0];
    const Place& p = *v.place;
    const int16_t dx = f.dx, dy = f.dy;
    char buf[12];

    // Header: city left, date right (y 2), line at y 13.
    g.setFont(u8g2_font_6x10_tr);
    g.drawStr(dx + 0, dy + 2, p.city());
    v.local.formatDate(buf);
    g.drawStr(dx + 127 - g.getStrWidth(buf), dy + 2, buf);
    g.drawHLine(dx + 0, dy + 13, 128);

    // Hero time.
    g.setFont(u8g2_font_logisoso32_tn);
    drawTime(g, dx + 0, dy + 16, v.local, f.colon);

    // Icon + temperature under it.
    Icons::draw(g, v.stale ? IconId::Unknown : Weather::icon(p.icon(), p.status()), dx + 101, dy + 16, 24);
    g.setFont(u8g2_font_6x10_tr);
    if (!v.stale) {
        Weather::formatTemp(p.temp(), buf);
        const int16_t w = degreeTextWidth(g, buf, 1) + g.getStrWidth("C");
        const int16_t x = dx + 101 + 12 - w / 2;
        const int16_t after = drawDegreeText(g, x, dy + 42, buf, 1);
        g.drawStr(x + after, dy + 42, "C");
    }

    // Footer: line at y 51, status + details at y 55.
    g.drawHLine(dx + 0, dy + 51, 128);
    const char* status = v.stale ? "NO DATA" : p.status();
    g.drawStr(dx + 0, dy + 55, status);
    if (!v.stale) drawDetails(g, p, dx + g.getStrWidth(status) + 6, dx + 127, dy + 55);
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
        const int16_t w = degreeTextWidth(g, hi, 1) + degreeTextWidth(g, lo, 1) + g.getStrWidth(hum);
        int16_t x = right - w;
        if (x < minX) continue;
        x += drawDegreeText(g, x, y, hi, 1);
        x += drawDegreeText(g, x, y, lo, 1);
        g.drawStr(x, y, hum);
        return;
    }
    // Nothing fits: the status text wins.
}
