import pytest
from fastapi.testclient import TestClient
from app.weather import map_status
# Create tests/test_weather.py (keep your test_clear_at_night):
import httpx
import respx
from app.weather import WEATHER_URL
from app.weather import _cache


def test_clear_at_night():
    assert map_status("Clear", "01n") == "CLEAR"


# A fake OWM answer: only the fields to_contract reads.
# Pick numbers that test something: 7.5 → round → ?   (remember banker's rounding)
OWM_OK = {
    "timezone": 25200,
    "main": {"temp": 7.5, "temp_min": 3.2, "temp_max": 9.6, "humidity": 82},
    "weather": [{"main": "Clear", "icon": "01n"}],
}
HANOI = {"label": "hanoi", "query": "hanoi", "lat": 21.03, "lon": 105.85, "country": "VN"}


@respx.mock                      # inside this test, respx intercepts ALL httpx requests
def test_display_real_weather_mapped(client):
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
    # TODO 1: r = GET /api/display ; assert status 200
    # TODO 2: place = r.json()["places"][0]
    #         assert each field: tz, temp, hi, lo, hum, icon, status
    #         (work out the expected values by hand from OWM_OK, don't copy the output!)
    # TODO 3: assert route.called
    r = client.get("/api/display")
    assert r.status_code == 200
    place = r.json()["places"][0]
    assert place["tz"] == 25200
    assert place["temp"] == 8
    assert place["hi"] == 10
    assert place["lo"] == 3
    assert place["hum"] == 82
    assert place["icon"] == "01n"
    assert place["status"] == "CLEAR"
    assert route.called


@respx.mock
def test_cache_hit_calls_owm_once(client):
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
    # TODO: GET /api/display TWICE, then assert route.call_count == 1
    client.get("/api/display")
    client.get("/api/display")
    assert route.call_count == 1


@respx.mock
def test_owm_down_no_cache_503(client):
    # side_effect = "instead of answering, raise this" → like the network being unreachable
    respx.get(WEATHER_URL).mock(side_effect=httpx.ConnectError("no network"))
    client.put("/api/places/0", json=HANOI)
    # TODO: assert GET /api/display gives 503
    r = client.get("/api/display")
    assert r.status_code == 503


@respx.mock
def test_owm_down_serves_stale(client):
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
    # TODO 1: first GET /api/display → 200 (fills the cache)
    # TODO 2: make the cache entry OLD so the next call is a miss.
    #         hint: _cache[key] = (saved_at, data). Replace saved_at with something
    #         far in the past, e.g. saved_at - 10_000.  (key = (21.03, 105.85))
    # TODO 3: switch OWM to "broken":  route.mock(return_value=httpx.Response(500))
    # TODO 4: second GET → still 200, and temp is still the old value
    client.get("/api/display")
    _cache[(21.03, 105.85)] = (_cache[(21.03, 105.85)][0] - 10_000, _cache[(21.03, 105.85)][1])
    route.mock(return_value=httpx.Response(500))
    r = client.get("/api/display")
    assert r.status_code == 200
    place = r.json()["places"][0]
    assert place["temp"] == 8  