#include "Icons.h"
#include "IconData.h"

void Icons::draw(U8G2& g, IconId id, int16_t x, int16_t y, uint8_t size) {
    uint8_t i = (uint8_t)id;
    if (i >= Weather::kIconCount) i = (uint8_t)IconId::Unknown;
    if (size == kLarge) {
        g.drawXBMP(x, y, kLarge, kLarge, kIcon24[i]);
    } else {
        g.drawXBMP(x, y, kSmall, kSmall, kIcon16[i]);
    }
}
