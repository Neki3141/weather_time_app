#pragma once

// OLED (SSD1315, driven as SSD1306) on software SPI.
#define OLED_CLK 13   // module D0
#define OLED_MOSI 11  // module D1
#define OLED_CS 10
#define OLED_DC 9
#define OLED_RST 8

#define HTTP_TIMEOUT_MS 3000UL
#define WIFI_RETRY_MS 30000UL
#define BODY_MAX 512
#define API_PATH "/api/display"

// Retry interval before the first successful poll (seconds).
#define FIRST_POLL_RETRY_S 10
