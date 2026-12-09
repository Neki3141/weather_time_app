#include "DrawUtil.h"

static void two(char* out, uint8_t v) {
    out[0] = (char)('0' + (v / 10) % 10);
    out[1] = (char)('0' + v % 10);
    out[2] = '\0';
}

int16_t timeWidth(U8G2& g) {
    return 2 * g.getStrWidth("00") + g.getStrWidth(":") + 2;
}

int16_t drawTime(U8G2& g, int16_t x, int16_t y, uint8_t hour, uint8_t minute, bool colon) {
    char buf[3];
    const int16_t wDigits = g.getStrWidth("00");
    const int16_t wColon = g.getStrWidth(":") + 2;
    two(buf, hour);
    g.drawStr(x, y, buf);
    if (colon) g.drawStr(x + wDigits + 1, y, ":");
    two(buf, minute);
    g.drawStr(x + wDigits + wColon, y, buf);
    return 2 * wDigits + wColon;
}

int16_t degreeTextWidth(U8G2& g, const char* text, uint8_t r) {
    return g.getStrWidth(text) + 2 * r + 2;
}

int16_t drawDegreeText(U8G2& g, int16_t x, int16_t y, const char* text, uint8_t r) {
    const int16_t w = g.getStrWidth(text);
    g.drawStr(x, y, text);
    g.drawCircle(x + w + 1 + r, y + r, r);
    return w + 2 * r + 2;
}
