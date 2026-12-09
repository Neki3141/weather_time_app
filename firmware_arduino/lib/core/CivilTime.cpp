#include "CivilTime.h"

static const char kWeekdays[7][4] = {"SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"};
static const char kMonths[12][4] = {"JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                                    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"};

static int32_t floorDiv(int64_t a, int32_t b) {
    int64_t q = a / b;
    if ((a % b != 0) && ((a < 0) != (b < 0))) --q;
    return (int32_t)q;
}

LocalTime toLocal(uint32_t utc, int32_t tzOffsetSec) {
    const int64_t local = (int64_t)utc + tzOffsetSec;
    const int32_t days = floorDiv(local, 86400L);
    const int32_t secs = (int32_t)(local - (int64_t)days * 86400L);

    LocalTime t;
    t.hour = (uint8_t)(secs / 3600);
    t.minute = (uint8_t)((secs % 3600) / 60);
    t.second = (uint8_t)(secs % 60);
    t.weekday = (uint8_t)(((days % 7) + 11) % 7); // 1970-01-01 was a Thursday (4)

    // Howard Hinnant's civil_from_days.
    const int32_t z = days + 719468L;
    const int32_t era = floorDiv(z, 146097L);
    const int32_t doe = z - era * 146097L;
    const int32_t yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    const int32_t doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    const int32_t mp = (5 * doy + 2) / 153;
    const int32_t d = doy - (153 * mp + 2) / 5 + 1;
    const int32_t m = mp < 10 ? mp + 3 : mp - 9;
    const int32_t y = yoe + era * 400 + (m <= 2 ? 1 : 0);

    t.year = (uint16_t)y;
    t.month = (uint8_t)m;
    t.day = (uint8_t)d;
    return t;
}

const char* weekdayName(uint8_t weekday) {
    return weekday < 7 ? kWeekdays[weekday] : "???";
}

const char* monthName(uint8_t month) {
    return (month >= 1 && month <= 12) ? kMonths[month - 1] : "???";
}

static void put2(char* out, uint8_t v) {
    out[0] = (char)('0' + (v / 10) % 10);
    out[1] = (char)('0' + v % 10);
}

static void put3(char* out, const char* s) {
    out[0] = s[0];
    out[1] = s[1];
    out[2] = s[2];
}

void formatDate(const LocalTime& t, char* out) {
    put3(out, weekdayName(t.weekday));
    out[3] = ' ';
    put2(out + 4, t.day);
    out[6] = ' ';
    put3(out + 7, monthName(t.month));
    out[10] = '\0';
}

void formatHHMM(const LocalTime& t, bool colon, char* out) {
    put2(out, t.hour);
    out[2] = colon ? ':' : ' ';
    put2(out + 3, t.minute);
    out[5] = '\0';
}
