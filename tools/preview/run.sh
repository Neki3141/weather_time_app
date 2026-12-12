#!/usr/bin/env bash
# Render firmware layouts to PNGs on a PC (no board needed).
# Needs: g++, gcc, python3. Run `pio run` in firmware_arduino once first (fetches U8g2).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
FW="$HERE/../../firmware_arduino"
CLIB="$FW/.pio/libdeps/uno_wifi_rev2/U8g2/src/clib"
BUILD="$HERE/build"
mkdir -p "$BUILD" "$HERE/out"
if [ ! -f "$BUILD/libu8g2.a" ]; then
  for c in "$CLIB"/*.c; do gcc -O1 -c "$c" -I"$CLIB" -o "$BUILD/$(basename "$c" .c).o"; done
  ar rcs "$BUILD/libu8g2.a" "$BUILD"/*.o
fi
g++ -std=c++11 -O1 -I"$HERE/shim" -I"$CLIB" -I"$FW/src" -I"$FW/lib/core" -I"$FW/include" \
  "$HERE/preview.cpp" "$FW"/src/display/*.cpp "$FW"/lib/core/clock/LocalTime.cpp "$FW"/lib/core/contract/Place.cpp "$FW"/lib/core/weather/Weather.cpp \
  "$BUILD/libu8g2.a" -o "$BUILD/preview"
status=0
cd "$HERE" && "$BUILD/preview" || status=$?   # non-zero: a burn-in room check failed (see FAIL lines)
python3 "$HERE/pbm2png.py" "$HERE"/out/*.pbm
exit $status
