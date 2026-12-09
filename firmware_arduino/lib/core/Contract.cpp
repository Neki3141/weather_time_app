#include "Contract.h"
#include <ArduinoJson.h>

static const uint8_t kDefaultRotate = 8;
static const uint16_t kDefaultPoll = 60;
// Any server clock earlier than this (2020-09-13) is treated as missing/broken.
static const uint32_t kMinPlausibleUtc = 1600000000UL;

template <typename T>
static T clampVal(long v, T lo, T hi) {
    if (v < (long)lo) return lo;
    if (v > (long)hi) return hi;
    return (T)v;
}

static void copyBounded(char* dst, size_t cap, const char* src) {
    size_t i = 0;
    if (src) {
        for (; i + 1 < cap && src[i] != '\0'; ++i) dst[i] = src[i];
    }
    dst[i] = '\0';
}

bool parseDisplayJson(const char* json, DisplayData& out) {
    JsonDocument doc;
    if (deserializeJson(doc, json)) return false;
    if (doc["v"].as<int>() != 1) return false;

    JsonArrayConst places = doc["places"].as<JsonArrayConst>();
    if (places.isNull() || places.size() == 0) return false;

    DisplayData tmp;
    const int layout = doc["layout"] | 1;
    tmp.layout = (layout == 2) ? 2 : 1;
    tmp.rotate = clampVal<uint8_t>(doc["rotate"] | (long)kDefaultRotate, 3, 60);
    tmp.poll = clampVal<uint16_t>(doc["poll"] | (long)kDefaultPoll, 10, 600);
    if (!doc["utc"].is<uint32_t>()) return false;
    tmp.utc = doc["utc"].as<uint32_t>();
    if (tmp.utc < kMinPlausibleUtc) return false;

    tmp.count = 0;
    for (JsonObjectConst p : places) {
        if (tmp.count >= 2) break;
        Place& dst = tmp.places[tmp.count++];
        copyBounded(dst.city, sizeof dst.city, p["city"] | "");
        copyBounded(dst.icon, sizeof dst.icon, p["icon"] | "");
        copyBounded(dst.status, sizeof dst.status, p["status"] | "");
        dst.tz = p["tz"] | 0L;
        dst.temp = (int16_t)(p["temp"] | 0);
        dst.hi = (int16_t)(p["hi"] | 0);
        dst.lo = (int16_t)(p["lo"] | 0);
        dst.hum = clampVal<uint8_t>(p["hum"] | 0L, 0, 100);
    }

    out = tmp;
    return true;
}
