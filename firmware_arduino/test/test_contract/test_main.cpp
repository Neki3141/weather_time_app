#include <unity.h>
#include <stdio.h>
#include <string.h>
#include "Contract.h"

void setUp() {}
void tearDown() {}

static const char* SAMPLE =
    "{\"v\":1,\"layout\":1,\"rotate\":8,\"poll\":60,\"utc\":1765280000,\"places\":["
    "{\"city\":\"AMSTERDAM\",\"tz\":3600,\"temp\":7,\"hi\":9,\"lo\":3,\"hum\":82,\"icon\":\"04d\",\"status\":\"CLOUDY\"},"
    "{\"city\":\"NEW YORK\",\"tz\":-18000,\"temp\":-2,\"hi\":1,\"lo\":-5,\"hum\":60,\"icon\":\"01d\",\"status\":\"SUNNY\"}]}";

static const char* ONE_PLACE_PREFIX = "{\"v\":1,\"utc\":1765280000,";
static const char* PLACE_A = "{\"city\":\"A\",\"tz\":0,\"temp\":1,\"hi\":2,\"lo\":0,\"hum\":50,\"icon\":\"01d\",\"status\":\"SUNNY\"}";

static bool parseWith(const char* extra, DisplayData& out) {
    static char buf[512];
    snprintf(buf, sizeof buf, "%s%s\"places\":[%s]}", ONE_PLACE_PREFIX, extra, PLACE_A);
    return parseDisplayJson(buf, out);
}

void test_parses_sample() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseDisplayJson(SAMPLE, d));
    TEST_ASSERT_EQUAL(1, d.layout);
    TEST_ASSERT_EQUAL(8, d.rotate);
    TEST_ASSERT_EQUAL(60, d.poll);
    TEST_ASSERT_EQUAL_UINT32(1765280000UL, d.utc);
    TEST_ASSERT_EQUAL(2, d.count);
    const Place& a = d.places[0];
    TEST_ASSERT_EQUAL_STRING("AMSTERDAM", a.city);
    TEST_ASSERT_EQUAL(3600, a.tz);
    TEST_ASSERT_EQUAL(7, a.temp);
    TEST_ASSERT_EQUAL(9, a.hi);
    TEST_ASSERT_EQUAL(3, a.lo);
    TEST_ASSERT_EQUAL(82, a.hum);
    TEST_ASSERT_EQUAL_STRING("04d", a.icon);
    TEST_ASSERT_EQUAL_STRING("CLOUDY", a.status);
    TEST_ASSERT_EQUAL_STRING("NEW YORK", d.places[1].city);
    TEST_ASSERT_EQUAL(-18000, d.places[1].tz);
    TEST_ASSERT_EQUAL(-2, d.places[1].temp);
}

void test_rejects_wrong_version() {
    DisplayData d;
    TEST_ASSERT_FALSE(parseDisplayJson("{\"v\":2,\"utc\":1765280000,\"places\":[{\"city\":\"A\"}]}", d));
}

void test_rejects_missing_version() {
    DisplayData d;
    TEST_ASSERT_FALSE(parseDisplayJson("{\"utc\":1765280000,\"places\":[{\"city\":\"A\"}]}", d));
}

void test_rejects_zero_places() {
    DisplayData d;
    TEST_ASSERT_FALSE(parseDisplayJson("{\"v\":1,\"utc\":1765280000,\"places\":[]}", d));
}

void test_ignores_third_place() {
    char buf[512];
    snprintf(buf, sizeof buf, "{\"v\":1,\"utc\":1765280000,\"places\":[%s,%s,%s]}", PLACE_A, PLACE_A, PLACE_A);
    DisplayData d;
    TEST_ASSERT_TRUE(parseDisplayJson(buf, d));
    TEST_ASSERT_EQUAL(2, d.count);
}

void test_truncates_long_strings() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseDisplayJson(
        "{\"v\":1,\"utc\":1765280000,\"places\":[{\"city\":\"VERY LONG CITY NAME\",\"status\":\"THUNDERSTORM\",\"icon\":\"11dxx\"}]}", d));
    TEST_ASSERT_EQUAL_STRING("VERY LONG ", d.places[0].city);
    TEST_ASSERT_EQUAL_STRING("THUNDERS", d.places[0].status);
    TEST_ASSERT_EQUAL_STRING("11d", d.places[0].icon);
}

void test_clamps_layout() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseWith("\"layout\":3,", d));
    TEST_ASSERT_EQUAL(1, d.layout);
    TEST_ASSERT_TRUE(parseWith("\"layout\":2,", d));
    TEST_ASSERT_EQUAL(2, d.layout);
}

void test_clamps_poll_and_rotate() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseWith("\"poll\":0,\"rotate\":1,", d));
    TEST_ASSERT_EQUAL(10, d.poll);
    TEST_ASSERT_EQUAL(3, d.rotate);
    TEST_ASSERT_TRUE(parseWith("\"poll\":9999,\"rotate\":999,", d));
    TEST_ASSERT_EQUAL(600, d.poll);
    TEST_ASSERT_EQUAL(60, d.rotate);
}

void test_defaults_when_missing() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseWith("", d));
    TEST_ASSERT_EQUAL(8, d.rotate);
    TEST_ASSERT_EQUAL(60, d.poll);
    TEST_ASSERT_EQUAL(1, d.layout);
}

void test_garbage_keeps_old_data() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseDisplayJson(SAMPLE, d));
    TEST_ASSERT_FALSE(parseDisplayJson("{\"v\":1,\"pla", d));
    TEST_ASSERT_EQUAL(2, d.count);
    TEST_ASSERT_EQUAL_STRING("AMSTERDAM", d.places[0].city);
}

void test_not_json_keeps_old_data() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseDisplayJson(SAMPLE, d));
    TEST_ASSERT_FALSE(parseDisplayJson("<html>", d));
    TEST_ASSERT_EQUAL_UINT32(1765280000UL, d.utc);
}

// Output of tools/fake_server.py (utc fixed) must parse on the device.
static const char* FAKE_SERVER_PAYLOAD = "{\"v\":1,\"layout\":1,\"rotate\":8,\"poll\":15,\"utc\":1765280000,\"places\":[{\"city\":\"AMSTERDAM\",\"tz\":3600,\"temp\":7,\"hi\":9,\"lo\":3,\"hum\":82,\"icon\":\"04d\",\"status\":\"CLOUDY\"},{\"city\":\"NEW YORK\",\"tz\":-18000,\"temp\":-2,\"hi\":1,\"lo\":-5,\"hum\":60,\"icon\":\"01d\",\"status\":\"SUNNY\"}]}";

void test_parses_fake_server_payload() {
    TEST_ASSERT_LESS_THAN(512, strlen(FAKE_SERVER_PAYLOAD));
    DisplayData d;
    TEST_ASSERT_TRUE(parseDisplayJson(FAKE_SERVER_PAYLOAD, d));
    TEST_ASSERT_EQUAL(2, d.count);
    TEST_ASSERT_EQUAL(15, d.poll);
    TEST_ASSERT_EQUAL_STRING("NEW YORK", d.places[1].city);
}

void test_rejects_missing_utc() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseDisplayJson(SAMPLE, d));
    TEST_ASSERT_FALSE(parseDisplayJson("{\"v\":1,\"places\":[{\"city\":\"A\"}]}", d));
    TEST_ASSERT_FALSE(parseDisplayJson("{\"v\":1,\"utc\":\"soon\",\"places\":[{\"city\":\"A\"}]}", d));
    TEST_ASSERT_FALSE(parseDisplayJson("{\"v\":1,\"utc\":0,\"places\":[{\"city\":\"A\"}]}", d));
    TEST_ASSERT_FALSE(parseDisplayJson("{\"v\":1,\"utc\":-5,\"places\":[{\"city\":\"A\"}]}", d));
    TEST_ASSERT_EQUAL_UINT32(1765280000UL, d.utc); // old data kept
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_parses_sample);
    RUN_TEST(test_rejects_wrong_version);
    RUN_TEST(test_rejects_missing_version);
    RUN_TEST(test_rejects_zero_places);
    RUN_TEST(test_ignores_third_place);
    RUN_TEST(test_truncates_long_strings);
    RUN_TEST(test_clamps_layout);
    RUN_TEST(test_clamps_poll_and_rotate);
    RUN_TEST(test_defaults_when_missing);
    RUN_TEST(test_garbage_keeps_old_data);
    RUN_TEST(test_not_json_keeps_old_data);
    RUN_TEST(test_parses_fake_server_payload);
    RUN_TEST(test_rejects_missing_utc);
    return UNITY_END();
}
