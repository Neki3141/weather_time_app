#include <unity.h>
#include "clock/LocalTime.h"

void setUp() {}
void tearDown() {}

static void assertTime(const LocalTime& t, int y, int mo, int d, int h, int mi, int s) {
    TEST_ASSERT_EQUAL(y, t.year());
    TEST_ASSERT_EQUAL(mo, t.month());
    TEST_ASSERT_EQUAL(d, t.day());
    TEST_ASSERT_EQUAL(h, t.hour());
    TEST_ASSERT_EQUAL(mi, t.minute());
    TEST_ASSERT_EQUAL(s, t.second());
}

// 1765280000 = 2025-12-09 11:33:20 UTC, Tuesday
void test_epoch_zero() {
    LocalTime t = LocalTime::fromUtc(0, 0);
    assertTime(t, 1970, 1, 1, 0, 0, 0);
    TEST_ASSERT_EQUAL(4, t.weekday());
}

void test_known_instant() {
    LocalTime t = LocalTime::fromUtc(1765280000UL, 0);
    assertTime(t, 2025, 12, 9, 11, 33, 20);
    TEST_ASSERT_EQUAL(2, t.weekday());
}

void test_positive_tz() {
    TEST_ASSERT_EQUAL(12, LocalTime::fromUtc(1765280000UL, 3600).hour());
}

void test_negative_tz_prev_day() {
    LocalTime t = LocalTime::fromUtc(1765245600UL, -18000);
    assertTime(t, 2025, 12, 8, 21, 0, 0);
    TEST_ASSERT_EQUAL(1, t.weekday());
}

void test_tz_plus14_next_day() {
    assertTime(LocalTime::fromUtc(1765280000UL, 50400), 2025, 12, 10, 1, 33, 20);
}

void test_leap_day() {
    assertTime(LocalTime::fromUtc(1709164800UL, 0), 2024, 2, 29, 0, 0, 0);
}

void test_names() {
    LocalTime t = LocalTime::fromUtc(1765280000UL, 0);
    TEST_ASSERT_EQUAL_STRING("TUE", t.weekdayName());
    TEST_ASSERT_EQUAL_STRING("DEC", t.monthName());
}

void test_format_date() {
    char buf[11];
    LocalTime::fromUtc(1765280000UL, 0).formatDate(buf);
    TEST_ASSERT_EQUAL_STRING("TUE 09 DEC", buf);
}

void test_format_hhmm() {
    char buf[6];
    LocalTime t = LocalTime::fromUtc(1765280000UL, 0);
    t.formatHHMM(true, buf);
    TEST_ASSERT_EQUAL_STRING("11:33", buf);
    t.formatHHMM(false, buf);
    TEST_ASSERT_EQUAL_STRING("11 33", buf);
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_epoch_zero);
    RUN_TEST(test_known_instant);
    RUN_TEST(test_positive_tz);
    RUN_TEST(test_negative_tz_prev_day);
    RUN_TEST(test_tz_plus14_next_day);
    RUN_TEST(test_leap_day);
    RUN_TEST(test_names);
    RUN_TEST(test_format_date);
    RUN_TEST(test_format_hhmm);
    return UNITY_END();
}
