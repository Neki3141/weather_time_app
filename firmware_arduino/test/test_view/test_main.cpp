#include <unity.h>
#include "schedule/BurnIn.h"
#include "clock/DeviceClock.h"
#include "schedule/PollPolicy.h"
#include "weather/Weather.h"

void setUp() {}
void tearDown() {}

// ---- Weather ----
void test_icon_map() {
    TEST_ASSERT_EQUAL((int)IconId::Sun, (int)Weather::icon("01d", "SUNNY"));
    TEST_ASSERT_EQUAL((int)IconId::Moon, (int)Weather::icon("01n", "CLEAR"));
    TEST_ASSERT_EQUAL((int)IconId::PartlyCloudy, (int)Weather::icon("02d", ""));
    TEST_ASSERT_EQUAL((int)IconId::PartlyCloudy, (int)Weather::icon("02n", ""));
    TEST_ASSERT_EQUAL((int)IconId::Cloud, (int)Weather::icon("03d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Cloud, (int)Weather::icon("04n", ""));
    TEST_ASSERT_EQUAL((int)IconId::Drizzle, (int)Weather::icon("09d", "DRIZZLE"));
    TEST_ASSERT_EQUAL((int)IconId::Rain, (int)Weather::icon("09d", "RAIN"));
    TEST_ASSERT_EQUAL((int)IconId::Rain, (int)Weather::icon("10n", ""));
    TEST_ASSERT_EQUAL((int)IconId::Storm, (int)Weather::icon("11d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Snow, (int)Weather::icon("13d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Fog, (int)Weather::icon("50d", ""));
    TEST_ASSERT_EQUAL((int)IconId::Unknown, (int)Weather::icon("", ""));
    TEST_ASSERT_EQUAL((int)IconId::Unknown, (int)Weather::icon("99x", ""));
}

void test_format_temp() {
    char buf[5];
    const int16_t in[] = {7, 0, -2, 23, -12, -40, 100};
    const char* exp[] = {"+7", "0", "-2", "23", "-12", "-40", "100"};
    for (int i = 0; i < 7; ++i) {
        Weather::formatTemp(in[i], buf);
        TEST_ASSERT_EQUAL_STRING(exp[i], buf);
    }
}

void test_temp_uses_big_font() {
    TEST_ASSERT_TRUE(Weather::tempUsesBigFont("+7"));
    TEST_ASSERT_TRUE(Weather::tempUsesBigFont("-2"));
    TEST_ASSERT_TRUE(Weather::tempUsesBigFont("23"));
    TEST_ASSERT_FALSE(Weather::tempUsesBigFont("-12"));
    TEST_ASSERT_FALSE(Weather::tempUsesBigFont("100"));
}

// ---- DeviceClock ----
void test_clock_now() {
    DeviceClock c;
    TEST_ASSERT_FALSE(c.valid());
    c.sync(1000, 5000);
    TEST_ASSERT_TRUE(c.valid());
    TEST_ASSERT_EQUAL_UINT32(1003, c.now(8999));
}

void test_now_utc_survives_millis_wrap() {
    DeviceClock c;
    c.sync(1000, 0xFFFFF000UL);
    TEST_ASSERT_EQUAL_UINT32(1007, c.now(0x00000BB8UL)); // 4096 + 3000 ms elapsed
}

void test_clock_rebase_keeps_time() {
    DeviceClock c;
    c.sync(1000, 5000);
    c.rebase(8999);
    TEST_ASSERT_EQUAL_UINT32(1003, c.now(8999));
    TEST_ASSERT_EQUAL_UINT32(1004, c.now(9000)); // no lost fraction
}

void test_clock_survives_50_days_without_sync() {
    DeviceClock c;
    c.sync(1000, 0);
    uint32_t ms = 0;
    for (uint32_t h = 0; h < 50UL * 24; ++h) { // rebased hourly, as the app does
        ms += 3600000UL;
        c.rebase(ms);
    }
    TEST_ASSERT_EQUAL_UINT32(1000 + 50UL * 86400, c.now(ms));
}

// ---- PollPolicy ----
void test_stale_before_30_min() {
    PollPolicy p;
    p.onSuccess(0);
    TEST_ASSERT_FALSE(p.isStale(1799999UL));
}

void test_stale_at_30_min() {
    PollPolicy p;
    p.onSuccess(0);
    TEST_ASSERT_TRUE(p.isStale(1800000UL));
}

void test_stale_across_wrap() {
    PollPolicy p;
    p.onSuccess(0xFFFFFF00UL);
    TEST_ASSERT_FALSE(p.isStale(1000));
}

void test_stale_latch_stays_stale_until_success() {
    PollPolicy p;
    p.onSuccess(0);
    TEST_ASSERT_TRUE(p.isStale(1800000UL));
    TEST_ASSERT_TRUE(p.isStale(1000)); // millis wrapped: still stale
    p.onSuccess(2000);
    TEST_ASSERT_FALSE(p.isStale(3000));
}

void test_has_data() {
    PollPolicy p;
    TEST_ASSERT_FALSE(p.hasData());
    p.onFailure();
    TEST_ASSERT_FALSE(p.hasData());
    p.onSuccess(0);
    TEST_ASSERT_TRUE(p.hasData());
}

// Every failed poll can block ~10 s inside WiFiNINA's connect, so back off.
void test_retry_delay_before_first_data() {
    PollPolicy p;
    p.onFailure();
    TEST_ASSERT_EQUAL(10, p.nextDelaySec(60));
    for (int i = 0; i < 4; ++i) p.onFailure();
    TEST_ASSERT_EQUAL(10, p.nextDelaySec(60));
}

void test_retry_delay_after_success_uses_poll() {
    PollPolicy p;
    p.onSuccess(0);
    TEST_ASSERT_EQUAL(60, p.nextDelaySec(60));
    p.onFailure();
    TEST_ASSERT_EQUAL(15, p.nextDelaySec(15));
}

void test_retry_delay_backs_off_on_repeated_failures() {
    PollPolicy p;
    p.onSuccess(0);
    p.onFailure();
    p.onFailure();
    TEST_ASSERT_EQUAL(120, p.nextDelaySec(15));
    p.onFailure();
    TEST_ASSERT_EQUAL(300, p.nextDelaySec(15));
    TEST_ASSERT_EQUAL(600, p.nextDelaySec(600));
    for (int i = 0; i < 300; ++i) p.onFailure(); // counter must not overflow back to 0
    TEST_ASSERT_EQUAL(300, p.nextDelaySec(15));
    p.onSuccess(1);
    TEST_ASSERT_EQUAL(15, p.nextDelaySec(15));
}

// ---- BurnIn ----
void test_burn_in_cycle() {
    const uint32_t times[] = {0, 180, 360, 540, 720};
    const int8_t ex[] = {0, 1, 1, 0, 0};
    const int8_t ey[] = {0, 0, 1, 1, 0};
    for (int i = 0; i < 5; ++i) {
        int8_t dx = -1, dy = -1;
        BurnIn::offset(times[i], dx, dy);
        TEST_ASSERT_EQUAL(ex[i], dx);
        TEST_ASSERT_EQUAL(ey[i], dy);
    }
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_icon_map);
    RUN_TEST(test_format_temp);
    RUN_TEST(test_temp_uses_big_font);
    RUN_TEST(test_clock_now);
    RUN_TEST(test_now_utc_survives_millis_wrap);
    RUN_TEST(test_clock_rebase_keeps_time);
    RUN_TEST(test_clock_survives_50_days_without_sync);
    RUN_TEST(test_stale_before_30_min);
    RUN_TEST(test_stale_at_30_min);
    RUN_TEST(test_stale_across_wrap);
    RUN_TEST(test_stale_latch_stays_stale_until_success);
    RUN_TEST(test_has_data);
    RUN_TEST(test_retry_delay_before_first_data);
    RUN_TEST(test_retry_delay_after_success_uses_poll);
    RUN_TEST(test_retry_delay_backs_off_on_repeated_failures);
    RUN_TEST(test_burn_in_cycle);
    return UNITY_END();
}
