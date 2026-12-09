#include <unity.h>
#include <string.h>
#include "View.h"

void setUp() {}
void tearDown() {}

static DisplayData makeData(uint8_t layout, uint8_t count, uint8_t rotate) {
    DisplayData d;
    memset(&d, 0, sizeof d);
    d.layout = layout;
    d.count = count;
    d.rotate = rotate;
    return d;
}

void test_icon_map() {
    TEST_ASSERT_EQUAL((int)IconId::Sun, (int)iconFor("01d", "SUNNY"));
    TEST_ASSERT_EQUAL((int)IconId::Moon, (int)iconFor("01n", "CLEAR"));
    TEST_ASSERT_EQUAL((int)IconId::PartlyCloudy, (int)iconFor("02d", ""));
    TEST_ASSERT_EQUAL((int)IconId::PartlyCloudy, (int)iconFor("02n", ""));
    TEST_ASSERT_EQUAL((int)IconId::Cloud, (int)iconFor("03d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Cloud, (int)iconFor("04n", ""));
    TEST_ASSERT_EQUAL((int)IconId::Drizzle, (int)iconFor("09d", "DRIZZLE"));
    TEST_ASSERT_EQUAL((int)IconId::Rain, (int)iconFor("09d", "RAIN"));
    TEST_ASSERT_EQUAL((int)IconId::Rain, (int)iconFor("10n", ""));
    TEST_ASSERT_EQUAL((int)IconId::Storm, (int)iconFor("11d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Snow, (int)iconFor("13d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Fog, (int)iconFor("50d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Unknown, (int)iconFor("", ""));
    TEST_ASSERT_EQUAL((int)IconId::Unknown, (int)iconFor("99x", ""));
}

void test_clock_now() {
    Clock c;
    clockSync(c, 1000, 5000);
    TEST_ASSERT_TRUE(c.valid);
    TEST_ASSERT_EQUAL_UINT32(1003, clockNow(c, 8999));
}

void test_now_utc_survives_millis_wrap() {
    Clock c;
    clockSync(c, 1000, 0xFFFFF000UL);
    TEST_ASSERT_EQUAL_UINT32(1007, clockNow(c, 0x00000BB8UL)); // 4096 + 3000 ms elapsed
}

void test_effective_layout() {
    TEST_ASSERT_EQUAL(2, effectiveLayout(makeData(2, 2, 8)));
    TEST_ASSERT_EQUAL(1, effectiveLayout(makeData(2, 1, 8)));
    TEST_ASSERT_EQUAL(1, effectiveLayout(makeData(1, 2, 8)));
}

void test_place_index_rotation() {
    DisplayData d = makeData(1, 2, 8);
    TEST_ASSERT_EQUAL(0, placeIndex(d, 0));
    TEST_ASSERT_EQUAL(0, placeIndex(d, 7));
    TEST_ASSERT_EQUAL(1, placeIndex(d, 8));
    TEST_ASSERT_EQUAL(0, placeIndex(d, 16));
    DisplayData one = makeData(1, 1, 8);
    TEST_ASSERT_EQUAL(0, placeIndex(one, 8));
}

void test_stale_before_30_min() { TEST_ASSERT_FALSE(isStale(0, 1799999UL)); }
void test_stale_at_30_min() { TEST_ASSERT_TRUE(isStale(0, 1800000UL)); }
void test_stale_across_wrap() { TEST_ASSERT_FALSE(isStale(0xFFFFFF00UL, 1000)); }

void test_burn_in_cycle() {
    const uint32_t times[] = {0, 180, 360, 540, 720};
    const int8_t ex[] = {0, 1, 1, 0, 0};
    const int8_t ey[] = {0, 0, 1, 1, 0};
    for (int i = 0; i < 5; ++i) {
        int8_t dx = -1, dy = -1;
        burnInOffset(times[i], dx, dy);
        TEST_ASSERT_EQUAL(ex[i], dx);
        TEST_ASSERT_EQUAL(ey[i], dy);
    }
}

void test_format_temp() {
    char buf[5];
    const int16_t in[] = {7, 0, -2, 23, -12, -40, 100};
    const char* exp[] = {"+7", "0", "-2", "23", "-12", "-40", "100"};
    for (int i = 0; i < 7; ++i) {
        formatTemp(in[i], buf);
        TEST_ASSERT_EQUAL_STRING(exp[i], buf);
    }
}

void test_temp_uses_big_font() {
    TEST_ASSERT_TRUE(tempUsesBigFont("+7"));
    TEST_ASSERT_TRUE(tempUsesBigFont("-2"));
    TEST_ASSERT_TRUE(tempUsesBigFont("23"));
    TEST_ASSERT_FALSE(tempUsesBigFont("-12"));
    TEST_ASSERT_FALSE(tempUsesBigFont("100"));
}

// Every failed poll can block ~10 s inside WiFiNINA's connect, so back off.
void test_retry_delay_before_first_data() {
    TEST_ASSERT_EQUAL(10, retryDelaySec(1, 60, false));
    TEST_ASSERT_EQUAL(10, retryDelaySec(5, 60, false));
}

void test_retry_delay_after_success_uses_poll() {
    TEST_ASSERT_EQUAL(60, retryDelaySec(0, 60, true));
    TEST_ASSERT_EQUAL(15, retryDelaySec(1, 15, true));
}

void test_retry_delay_backs_off_on_repeated_failures() {
    TEST_ASSERT_EQUAL(120, retryDelaySec(2, 15, true));
    TEST_ASSERT_EQUAL(300, retryDelaySec(3, 15, true));
    TEST_ASSERT_EQUAL(300, retryDelaySec(200, 15, true));
    TEST_ASSERT_EQUAL(600, retryDelaySec(3, 600, true));
}

void test_clock_rebase_keeps_time() {
    Clock c;
    clockSync(c, 1000, 5000);
    clockRebase(c, 8999);
    TEST_ASSERT_EQUAL_UINT32(1003, clockNow(c, 8999));
    TEST_ASSERT_EQUAL_UINT32(1004, clockNow(c, 9000)); // no lost fraction
}

void test_clock_survives_50_days_without_sync() {
    Clock c;
    clockSync(c, 1000, 0);
    uint32_t ms = 0;
    // 50 days, rebased hourly as main.cpp does.
    for (uint32_t h = 0; h < 50UL * 24; ++h) {
        ms += 3600000UL;
        clockRebase(c, ms);
    }
    TEST_ASSERT_EQUAL_UINT32(1000 + 50UL * 86400, clockNow(c, ms));
}

void test_stale_latch_stays_stale() {
    TEST_ASSERT_FALSE(staleLatch(false, 0, 1000));
    TEST_ASSERT_TRUE(staleLatch(false, 0, 1800000UL));
    // millis wrapped so isStale alone would say fresh again:
    TEST_ASSERT_TRUE(staleLatch(true, 0, 1000));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_icon_map);
    RUN_TEST(test_clock_now);
    RUN_TEST(test_now_utc_survives_millis_wrap);
    RUN_TEST(test_effective_layout);
    RUN_TEST(test_place_index_rotation);
    RUN_TEST(test_stale_before_30_min);
    RUN_TEST(test_stale_at_30_min);
    RUN_TEST(test_stale_across_wrap);
    RUN_TEST(test_burn_in_cycle);
    RUN_TEST(test_format_temp);
    RUN_TEST(test_temp_uses_big_font);
    RUN_TEST(test_retry_delay_before_first_data);
    RUN_TEST(test_retry_delay_after_success_uses_poll);
    RUN_TEST(test_retry_delay_backs_off_on_repeated_failures);
    RUN_TEST(test_clock_rebase_keeps_time);
    RUN_TEST(test_clock_survives_50_days_without_sync);
    RUN_TEST(test_stale_latch_stays_stale);
    return UNITY_END();
}
