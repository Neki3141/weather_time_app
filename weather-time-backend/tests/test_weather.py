"""Tests for app/weather.py: status mapping, OWM -> contract fields, cache, and failures.

OpenWeatherMap is never called: ``@respx.mock`` intercepts every httpx request in a test
and answers with the fake response set up in that test.
"""
import pytest
from fastapi.testclient import TestClient
from app.weather import map_status
import httpx
import respx
from app.weather import WEATHER_URL
from app.weather import _cache


def test_clear_at_night():
    """'Clear' with a night icon ('01n') shows CLEAR, not SUNNY."""
    assert map_status("Clear", "01n") == "CLEAR"


# A fake OWM answer: only the fields to_contract reads.
# 7.5 rounds to 8 and 9.6 to 10; note Python's round() uses banker's rounding (2.5 -> 2).
OWM_OK = {
    "timezone": 25200,
    "main": {"temp": 7.5, "temp_min": 3.2, "temp_max": 9.6, "humidity": 82},
    "weather": [{"main": "Clear", "icon": "01n"}],
}
HANOI = {"label": "hanoi", "query": "hanoi", "lat": 21.03, "lon": 105.85, "country": "VN"}


@respx.mock                      # inside this test, respx intercepts ALL httpx requests
def test_display_real_weather_mapped(client):
    """Every contract field comes out of OWM's JSON correctly (values worked out by hand)."""
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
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
    """Two display requests within the cache time call OWM only once."""
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
    client.get("/api/display")
    client.get("/api/display")
    assert route.call_count == 1


@respx.mock
def test_owm_down_no_cache_503(client):
    """OWM unreachable and nothing cached: /api/display answers 503."""
    # side_effect = "instead of answering, raise this" → like the network being unreachable
    respx.get(WEATHER_URL).mock(side_effect=httpx.ConnectError("no network"))
    client.put("/api/places/0", json=HANOI)
    r = client.get("/api/display")
    assert r.status_code == 503


@respx.mock
def test_owm_down_serves_stale(client):
    """OWM broken (500) after the cache expired: the old data is served, still 200."""
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
    client.get("/api/display")
    # Age the cache entry by 10 000 s so the next request is a cache miss.
    _cache[(21.03, 105.85)] = (_cache[(21.03, 105.85)][0] - 10_000, _cache[(21.03, 105.85)][1])
    route.mock(return_value=httpx.Response(500))
    r = client.get("/api/display")
    assert r.status_code == 200
    place = r.json()["places"][0]
    assert place["temp"] == 8
