#pragma once
#include <stdint.h>

enum class IconId : uint8_t { Sun, Moon, PartlyCloudy, Cloud, Drizzle, Rain, Storm, Snow, Fog, Unknown };

// Turns server weather values into what the screen shows.
class Weather {
public:
    static const uint8_t kIconCount = 10;

    // OpenWeatherMap icon id ("04d") -> icon. `status` tells drizzle from rain for 09x.
    static IconId icon(const char* code, const char* status);
    // Number only, e.g. "+7", "23", "-12" (the degree sign is drawn); out >= 5 bytes.
    static void formatTemp(int16_t t, char* out);
    // Layout 2 uses the big font when the number is at most 2 characters.
    static bool tempUsesBigFont(const char* tempText);
};
