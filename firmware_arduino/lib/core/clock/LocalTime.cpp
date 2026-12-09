#include "clock/LocalTime.h"

namespace {

const char kWeekdays[7][4] = {"SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"};
const char kMonths[12][4] = {"JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                             "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"};

int32_t floorDiv(int64_t a, int32_t b) {
    int64_t q = a / b;
    if ((a % b != 0) && ((a < 0) != (b < 0))) --q;
    return (int32_t)q;
}

void put2(char* out, uint8_t v) {
    out[0] = (char)('0' + (v / 10) % 10);
    out[1] = (char)('0' + v % 10);
}

void put3(char* out, const char* s) {
    out[0] = s[0];
    out[1] = s[1];
    out[2] = s[2];
}

} // namespace

LocalTime LocalTime::fromUtc(uint32_t utc, int32_t tzOffsetSec) {
    const int64_t local = (int64_t)utc + tzOffsetSec;
    const int32_t days = floorDiv(local, 86400L);
    const int32_t secs = (int32_t)(local - (int64_t)days * 86400L);

    LocalTime t;
    t.hour_ = (uint8_t)(secs / 3600);
    t.minute_ = (uint8_t)((secs % 3600) / 60);
    t.second_ = (uint8_t)(secs % 60);
    t.weekday_ = (uint8_t)(((days % 7) + 11) % 7); // 1970-01-01 was a Thursday (4)

    // Howard Hinnant's civil_from_days.
    const int32_t z = days + 719468L;
    const int32_t era = floorDiv(z, 146097L);
    const int32_t doe = z - era * 146097L;
    const int32_t yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    const int32_t doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    const int32_t mp = (5 * doy + 2) / 153;
    const int32_t m = mp < 10 ? mp + 3 : mp - 9;

    t.day_ = (uint8_t)(doy - (153 * mp + 2) / 5 + 1);
    t.month_ = (uint8_t)m;
    t.year_ = (uint16_t)(yoe + era * 400 + (m <= 2 ? 1 : 0));
    return t;
}

const char* LocalTime::weekdayName() const {
    return weekday_ < 7 ? kWeekdays[weekday_] : "???";
}

const char* LocalTime::monthName() const {
    return (month_ >= 1 && month_ <= 12) ? kMonths[month_ - 1] : "???";
}

void LocalTime::formatDate(char* out) const {
    put3(out, weekdayName());
    out[3] = ' ';
    put2(out + 4, day_);
    out[6] = ' ';
    put3(out + 7, monthName());
    out[10] = '\0';
}

void LocalTime::formatHHMM(bool colon, char* out) const {
    put2(out, hour_);
    out[2] = colon ? ':' : ' ';
    put2(out + 3, minute_);
    out[5] = '\0';
}
