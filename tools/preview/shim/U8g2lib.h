// Host-only stand-in for the Arduino U8g2 C++ class: wraps the U8g2 C core
// rendering into a full frame buffer (SSD1306 driver, output discarded), so the firmware layouts can be previewed on a PC.
#pragma once
#include <stdint.h>
#include "u8g2.h"

class U8G2 {
public:
    U8G2() { u8g2_Setup_ssd1306_128x64_noname_f(&u8g2_, U8G2_R0, u8x8_byte_empty, u8x8_dummy_cb); }
    // Pixel from the frame buffer (SSD1306 tile layout: 8 vertical pixels per byte).
    bool pixel(int x, int y) { return (u8g2_GetBufferPtr(&u8g2_)[(y / 8) * 128 + x] >> (y % 8)) & 1; }

    void setFont(const uint8_t* f) { u8g2_SetFont(&u8g2_, f); }
    void setFontPosTop() { u8g2_SetFontPosTop(&u8g2_); }
    void setFontMode(uint8_t m) { u8g2_SetFontMode(&u8g2_, m); }
    u8g2_uint_t drawStr(u8g2_uint_t x, u8g2_uint_t y, const char* s) { return u8g2_DrawStr(&u8g2_, x, y, s); }
    u8g2_uint_t getStrWidth(const char* s) { return u8g2_GetStrWidth(&u8g2_, s); }
    void drawHLine(u8g2_uint_t x, u8g2_uint_t y, u8g2_uint_t w) { u8g2_DrawHLine(&u8g2_, x, y, w); }
    void drawVLine(u8g2_uint_t x, u8g2_uint_t y, u8g2_uint_t h) { u8g2_DrawVLine(&u8g2_, x, y, h); }
    void drawBox(u8g2_uint_t x, u8g2_uint_t y, u8g2_uint_t w, u8g2_uint_t h) { u8g2_DrawBox(&u8g2_, x, y, w, h); }
    void setDrawColor(uint8_t c) { u8g2_SetDrawColor(&u8g2_, c); }
    void drawCircle(u8g2_uint_t x, u8g2_uint_t y, u8g2_uint_t r, uint8_t opt = U8G2_DRAW_ALL) { u8g2_DrawCircle(&u8g2_, x, y, r, opt); }
    void drawXBMP(u8g2_uint_t x, u8g2_uint_t y, u8g2_uint_t w, u8g2_uint_t h, const uint8_t* b) { u8g2_DrawXBMP(&u8g2_, x, y, w, h, b); }
    void firstPage() { u8g2_FirstPage(&u8g2_); }
    uint8_t nextPage() { return u8g2_NextPage(&u8g2_); }

private:
    u8g2_t u8g2_;
};
