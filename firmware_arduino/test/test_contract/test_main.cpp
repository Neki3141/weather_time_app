#include <unity.h>
#include <stdio.h>
#include <string.h>
#include "contract/DisplayData.h"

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
    return out.parse(buf);
}

void test_parses_sample() {
    DisplayData d;
    TEST_ASSERT_TRUE(d.parse(SAMPLE));
    TEST_ASSERT_EQUAL(1, d.requestedLayout());
    TEST_ASSERT_EQUAL(8, d.rotate());
    TEST_ASSERT_EQUAL(60, d.poll());
    TEST_ASSERT_EQUAL_UINT32(1765280000UL, d.utc());
    TEST_ASSERT_EQUAL(2, d.count());
    const Place& a = d.place(0);
    TEST_ASSERT_EQUAL_STRING("AMSTERDAM", a.city());
    TEST_ASSERT_EQUAL(3600, a.tz());
    TEST_ASSERT_EQUAL(7, a.temp());
    TEST_ASSERT_EQUAL(9, a.hi());
    TEST_ASSERT_EQUAL(3, a.lo());
    TEST_ASSERT_EQUAL(82, a.hum());
    TEST_ASSERT_EQUAL_STRING("04d", a.icon());
    TEST_ASSERT_EQUAL_STRING("CLOUDY", a.status());
    TEST_ASSERT_EQUAL_STRING("NEW YORK", d.place(1).city());
    TEST_ASSERT_EQUAL(-18000, d.place(1).tz());
    TEST_ASSERT_EQUAL(-2, d.place(1).temp());
}

void test_rejects_wrong_version() {
    DisplayData d;
    TEST_ASSERT_FALSE(d.parse("{\"v\":2,\"utc\":1765280000,\"places\":[{\"city\":\"A\"}]}"));
}

void test_rejects_missing_version() {
    DisplayData d;
    TEST_ASSERT_FALSE(d.parse("{\"utc\":1765280000,\"places\":[{\"city\":\"A\"}]}"));
}

void test_rejects_zero_places() {
    DisplayData d;
    TEST_ASSERT_FALSE(d.parse("{\"v\":1,\"utc\":1765280000,\"places\":[]}"));
}

void test_ignores_third_place() {
    char buf[512];
    snprintf(buf, sizeof buf, "{\"v\":1,\"utc\":1765280000,\"places\":[%s,%s,%s]}", PLACE_A, PLACE_A, PLACE_A);
    DisplayData d;
    TEST_ASSERT_TRUE(d.parse(buf));
    TEST_ASSERT_EQUAL(2, d.count());
}

void test_truncates_long_strings() {
    DisplayData d;
    TEST_ASSERT_TRUE(d.parse(
        "{\"v\":1,\"utc\":1765280000,\"places\":[{\"city\":\"VERY LONG CITY NAME\",\"status\":\"THUNDERSTORM\",\"icon\":\"11dxx\"}]}"));
    TEST_ASSERT_EQUAL_STRING("VERY LONG ", d.place(0).city());
    TEST_ASSERT_EQUAL_STRING("THUNDERS", d.place(0).status());
    TEST_ASSERT_EQUAL_STRING("11d", d.place(0).icon());
}

void test_clamps_layout() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseWith("\"layout\":3,", d));
    TEST_ASSERT_EQUAL(1, d.requestedLayout());
    TEST_ASSERT_TRUE(parseWith("\"layout\":2,", d));
    TEST_ASSERT_EQUAL(2, d.requestedLayout());
}

void test_clamps_poll_and_rotate() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseWith("\"poll\":0,\"rotate\":1,", d));
    TEST_ASSERT_EQUAL(10, d.poll());
    TEST_ASSERT_EQUAL(3, d.rotate());
    TEST_ASSERT_TRUE(parseWith("\"poll\":9999,\"rotate\":999,", d));
    TEST_ASSERT_EQUAL(600, d.poll());
    TEST_ASSERT_EQUAL(60, d.rotate());
}

void test_defaults_when_missing() {
    DisplayData d;
    TEST_ASSERT_TRUE(parseWith("", d));
    TEST_ASSERT_EQUAL(8, d.rotate());
    TEST_ASSERT_EQUAL(60, d.poll());
    TEST_ASSERT_EQUAL(1, d.requestedLayout());
}

void test_garbage_keeps_old_data() {
    DisplayData d;
    TEST_ASSERT_TRUE(d.parse(SAMPLE));
    TEST_ASSERT_FALSE(d.parse("{\"v\":1,\"pla"));
    TEST_ASSERT_EQUAL(2, d.count());
    TEST_ASSERT_EQUAL_STRING("AMSTERDAM", d.place(0).city());
}

void test_not_json_keeps_old_data() {
    DisplayData d;
    TEST_ASSERT_TRUE(d.parse(SAMPLE));
    TEST_ASSERT_FALSE(d.parse("<html>"));
    TEST_ASSERT_EQUAL_UINT32(1765280000UL, d.utc());
}

// Output of tools/fake_server.py (utc fixed) must parse on the device.
static const char* FAKE_SERVER_PAYLOAD = "{\"v\":1,\"layout\":1,\"rotate\":8,\"poll\":15,\"utc\":1765280000,\"places\":[{\"city\":\"AMSTERDAM\",\"tz\":3600,\"temp\":7,\"hi\":9,\"lo\":3,\"hum\":82,\"icon\":\"04d\",\"status\":\"CLOUDY\"},{\"city\":\"NEW YORK\",\"tz\":-18000,\"temp\":-2,\"hi\":1,\"lo\":-5,\"hum\":60,\"icon\":\"01d\",\"status\":\"SUNNY\"}]}";

void test_parses_fake_server_payload() {
    TEST_ASSERT_LESS_THAN(512, strlen(FAKE_SERVER_PAYLOAD));
    DisplayData d;
    TEST_ASSERT_TRUE(d.parse(FAKE_SERVER_PAYLOAD));
    TEST_ASSERT_EQUAL(2, d.count());
    TEST_ASSERT_EQUAL(15, d.poll());
    TEST_ASSERT_EQUAL_STRING("NEW YORK", d.place(1).city());
}

void test_rejects_missing_utc() {
    DisplayData d;
    TEST_ASSERT_TRUE(d.parse(SAMPLE));
    TEST_ASSERT_FALSE(d.parse("{\"v\":1,\"places\":[{\"city\":\"A\"}]}"));
    TEST_ASSERT_FALSE(d.parse("{\"v\":1,\"utc\":\"soon\",\"places\":[{\"city\":\"A\"}]}"));
    TEST_ASSERT_FALSE(d.parse("{\"v\":1,\"utc\":0,\"places\":[{\"city\":\"A\"}]}"));
    TEST_ASSERT_FALSE(d.parse("{\"v\":1,\"utc\":-5,\"places\":[{\"city\":\"A\"}]}"));
    TEST_ASSERT_EQUAL_UINT32(1765280000UL, d.utc()); // old data kept
}

void test_place_constructor_truncates() {
    Place p("VERY LONG CITY NAME", 3600, -12, -10, -15, 100, "13dx", "THUNDERSTORM");
    TEST_ASSERT_EQUAL_STRING("VERY LONG ", p.city());
    TEST_ASSERT_EQUAL_STRING("13d", p.icon());
    TEST_ASSERT_EQUAL_STRING("THUNDERS", p.status());
    TEST_ASSERT_EQUAL(-12, p.temp());
}

void test_default_display_data_is_empty() {
    DisplayData d;
    TEST_ASSERT_EQUAL(0, d.count());
    TEST_ASSERT_EQUAL(60, d.poll());
    TEST_ASSERT_FALSE(d.twoPlaces());
}

static void parseLayout(DisplayData& d, int layout, int places) {
    char buf[512];
    snprintf(buf, sizeof buf, "{\"v\":1,\"utc\":1765280000,\"layout\":%d,\"rotate\":8,\"places\":[%s%s%s]}",
             layout, PLACE_A, places == 2 ? "," : "", places == 2 ? PLACE_A : "");
    TEST_ASSERT_TRUE(d.parse(buf));
}

void test_two_places_only_when_layout2_and_two_places() {
    DisplayData d;
    parseLayout(d, 2, 2);
    TEST_ASSERT_TRUE(d.twoPlaces());
    parseLayout(d, 2, 1);
    TEST_ASSERT_FALSE(d.twoPlaces());
    parseLayout(d, 1, 2);
    TEST_ASSERT_FALSE(d.twoPlaces());
}

void test_place_index_rotation() {
    DisplayData d;
    parseLayout(d, 1, 2);
    TEST_ASSERT_EQUAL(0, d.placeIndex(0));
    TEST_ASSERT_EQUAL(0, d.placeIndex(7));
    TEST_ASSERT_EQUAL(1, d.placeIndex(8));
    TEST_ASSERT_EQUAL(0, d.placeIndex(16));
    parseLayout(d, 1, 1);
    TEST_ASSERT_EQUAL(0, d.placeIndex(8));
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
    RUN_TEST(test_place_constructor_truncates);
    RUN_TEST(test_default_display_data_is_empty);
    RUN_TEST(test_two_places_only_when_layout2_and_two_places);
    RUN_TEST(test_place_index_rotation);
    return UNITY_END();
}
