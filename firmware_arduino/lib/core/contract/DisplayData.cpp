#include "contract/DisplayData.h"
#include <ArduinoJson.h>

namespace {

const uint8_t kDefaultRotate = 8;
const uint16_t kDefaultPoll = 60;
// Any server clock earlier than this (2020-09-13) is treated as missing/broken.
const uint32_t kMinPlausibleUtc = 1600000000UL;

template <typename T>
T clampVal(long v, T lo, T hi) {
    if (v < (long)lo) return lo;
    if (v > (long)hi) return hi;
    return (T)v;
}

} // namespace

bool DisplayData::parse(const char* json) {
    JsonDocument doc;
    if (deserializeJson(doc, json)) return false;
    if (doc["v"].as<int>() != 1) return false;
    if (!doc["utc"].is<uint32_t>()) return false;

    JsonArrayConst places = doc["places"].as<JsonArrayConst>();
    if (places.isNull() || places.size() == 0) return false;

    DisplayData tmp;
    tmp.utc_ = doc["utc"].as<uint32_t>();
    if (tmp.utc_ < kMinPlausibleUtc) return false;
    tmp.layout_ = (doc["layout"] | 1) == 2 ? 2 : 1;
    tmp.rotate_ = clampVal<uint8_t>(doc["rotate"] | (long)kDefaultRotate, 3, 60);
    tmp.poll_ = clampVal<uint16_t>(doc["poll"] | (long)kDefaultPoll, 10, 600);

    for (JsonObjectConst p : places) {
        if (tmp.count_ >= 2) break;
        tmp.places_[tmp.count_++] = Place(p["city"] | "", p["tz"] | 0L, (int16_t)(p["temp"] | 0),
                                          (int16_t)(p["hi"] | 0), (int16_t)(p["lo"] | 0),
                                          clampVal<uint8_t>(p["hum"] | 0L, 0, 100), p["icon"] | "",
                                          p["status"] | "");
    }

    *this = tmp;
    return true;
}

uint8_t DisplayData::placeIndex(uint32_t nowUtc) const {
    if (count_ < 2 || rotate_ == 0) return 0;
    return (uint8_t)((nowUtc / rotate_) % count_);
}
