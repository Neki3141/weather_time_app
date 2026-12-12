// Renders the firmware layouts to PBM files for visual checks on a PC.
// Build + run: tools/preview/run.sh   (writes tools/preview/out/*.png)
#include <stdio.h>
#include "clock/LocalTime.h"
#include "display/Icons.h"
#include "display/Renderer.h"

static void save(U8G2& g, const char* name) {
    char path[256];
    snprintf(path, sizeof path, "out/%s.pbm", name);
    FILE* f = fopen(path, "w");
    fprintf(f, "P1\n128 64\n");
    for (int y = 0; y < 64; ++y) {
        for (int x = 0; x < 128; ++x) fputc(g.pixel(x, y) ? '1' : '0', f);
        fputc('\n', f);
    }
    fclose(f);
}

// Burn-in room check on an unshifted frame: the 1 px shift down must not push anything off
// the bottom, so row 63 must be empty. The divider column (x 63) is exempt: it spans the
// full height on purpose.
static int checkRoom(U8G2& g, const char* name) {
    int bad = 0;
    for (int x = 0; x < 128; ++x) {
        if (x == 63) continue;
        if (g.pixel(x, 63)) { printf("FAIL %s: pixel at row 63, x %d (no room to shift down)\n", name, x); ++bad; break; }
    }
    return bad;
}

static void shot(Renderer& r, U8G2& g, const char* name, bool two, const Place& a, const Place& b,
                 bool stale, uint32_t utc = 1765280000UL, int8_t dx = 0, int8_t dy = 0) {
    Frame f;
    f.views[0] = {&a, LocalTime::fromUtc(utc, a.tz()), stale};
    f.views[1] = {&b, LocalTime::fromUtc(utc, b.tz()), stale};
    f.dx = dx;
    f.dy = dy;
    r.setTwoPlaces(two);
    r.draw(f);
    save(g, name);
}

int main() {
    U8G2 g;
    Renderer r(g);
    const Place ams = Place("AMSTERDAM", 3600, 7, 9, 3, 82, "04d", "CLOUDY");
    const Place ny = Place("NEW YORK", -18000, -2, 1, -5, 60, "01d", "SUNNY");
    const Place longCold = Place("VERY LONG ", 3600, -12, -10, -15, 100, "13d", "SNOW");
    const Place rain = Place("HANOI", 25200, 23, 26, 21, 90, "09d", "DRIZZLE");
    const Place storm = Place("TOKYO", 32400, 12, 14, 9, 70, "11n", "STORM");

    shot(r, g, "layout1", false, ams, ny, false);
    shot(r, g, "layout1_cold_long", false, longCold, ny, false);
    shot(r, g, "layout1_stale", false, ams, ny, true);
    shot(r, g, "layout2", true, ams, ny, false);
    shot(r, g, "layout2_cold_long", true, longCold, rain, false);
    shot(r, g, "layout2_storm_stale", true, storm, ny, true);

    // Longest status (8 chars) + 3-char temperature in both columns, unshifted and shifted.
    const Place pc = Place("SAPPORO", 32400, -12, -10, -15, 80, "02d", "P.CLOUDY");
    int bad = 0;
    shot(r, g, "layout1_worst", false, pc, ny, false);
    bad += checkRoom(g, "layout1_worst");
    shot(r, g, "layout2_worst", true, longCold, pc, false);
    bad += checkRoom(g, "layout2_worst");
    shot(r, g, "layout2_stale_check", true, storm, ny, true);
    bad += checkRoom(g, "layout2_stale_check");
    shot(r, g, "layout2_worst_shifted", true, longCold, pc, false, 1765280000UL, 1, 1);
    r.splash("SERVER...");
    save(g, "splash");

    // Every icon at both sizes on one sheet.
    g.firstPage();
    do {
        for (uint8_t i = 0; i < Weather::kIconCount; ++i) {
            Icons::draw(g, (IconId)i, (i % 5) * 26, (i / 5) * 32, 24);
        }
    } while (g.nextPage());
    save(g, "icons24");
    g.firstPage();
    do {
        for (uint8_t i = 0; i < Weather::kIconCount; ++i) Icons::draw(g, (IconId)i, i * 18 % 126, (i / 7) * 20, 16);
    } while (g.nextPage());
    save(g, "icons16");
    return bad ? 1 : 0;
}
