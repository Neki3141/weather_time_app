#include "Icons.h"
#include "IconData.h"

void Icons::draw(U8G2& g, IconId id, int16_t x, int16_t y, uint8_t size) {
    uint8_t i = (uint8_t)id;
    if (i >= Weather::kIconCount) i = (uint8_t)IconId::Unknown;
    if (size == 24) {
        g.drawXBMP(x, y, 24, 24, kIcon24[i]);
    } else {
        g.drawXBMP(x, y, 16, 16, kIcon16[i]);
    }
}
