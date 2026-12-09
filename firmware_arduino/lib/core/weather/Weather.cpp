#include "weather/Weather.h"
#include <stdio.h>
#include <string.h>

IconId Weather::icon(const char* code, const char* status) {
    if (!code || strlen(code) < 2) return IconId::Unknown;
    const int n = (code[0] - '0') * 10 + (code[1] - '0');
    const bool night = code[2] == 'n';
    switch (n) {
        case 1: return night ? IconId::Moon : IconId::Sun;
        case 2: return IconId::PartlyCloudy;
        case 3:
        case 4: return IconId::Cloud;
        case 9: return (status && strncmp(status, "DRIZZLE", 7) == 0) ? IconId::Drizzle : IconId::Rain;
        case 10: return IconId::Rain;
        case 11: return IconId::Storm;
        case 13: return IconId::Snow;
        case 50: return IconId::Fog;
        default: return IconId::Unknown;
    }
}

void Weather::formatTemp(int16_t t, char* out) {
    if (t < -99) t = -99;
    if (t > 999) t = 999;
    snprintf(out, 5, (t > 0 && t < 10) ? "+%d" : "%d", (int)t);
}

bool Weather::tempUsesBigFont(const char* tempText) {
    return strlen(tempText) <= 2;
}
