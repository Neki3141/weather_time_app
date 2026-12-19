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
from app.config import settings
import asyncio
import time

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



async def hanging_owm(request):
    """Fake OWM that accepts the request but answers far too late."""

    await asyncio.sleep(5)
    return httpx.Response(200, json=OWM_OK)


@respx.mock
def test_hanging_owm_still_serves_stale_in_time(client):
    """OWM hangs, but cached (stale) weather must reach the Arduino within its 3 s."""

    # This route is used twice: first to prime the cache, then to hang the OWM request.
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
    client.get("/api/display")
    
    # make the cache entry stale by 10 000 s so the next request is a cache miss.
    _cache[(21.03, 105.85)] = (_cache[(21.03, 105.85)][0] - 10_000, _cache[(21.03, 105.85)][1])
    # This time, the route hangs instead of answering.
    route.mock(side_effect=hanging_owm) 
    # Start the timer before the request, so we can assert it returns in < 3 s.
    start = time.monotonic()
    r = client.get("/api/display")
    elapsed = time.monotonic() - start

    # Assert
    assert r.status_code == 200
    place = r.json()["places"][0]
    assert place["temp"] == 8
    assert elapsed < 3  

@respx.mock
def test_hanging_owm_no_cache_fails_fast(client, monkeypatch):
    """OWM hangs and nothing is cached: a quick 503, not a request stuck for the whole hang."""
    monkeypatch.setattr(settings, "owm_timeout_seconds", 0.2)   # tiny budget → fast test
    respx.get(WEATHER_URL).mock(side_effect=hanging_owm)
    client.put("/api/places/0", json=HANOI)

    start = time.monotonic()
    r = client.get("/api/display")
    elapsed = time.monotonic() - start

    assert r.status_code == 503
    assert elapsed < 1


AMSTERDAM = {"label": "amsterdam", "query": "amsterdam", "lat": 52.37, "lon": 4.89, "country": "NL"}


@respx.mock
def test_two_hanging_places_wait_in_parallel(client, monkeypatch):
    """Both places hang: the waits overlap (≈ 1 × timeout), they don't add up (2 × timeout)."""
    monkeypatch.setattr(settings, "owm_timeout_seconds", 0.5)
    route = respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))
    client.put("/api/places/0", json=HANOI)
    client.put("/api/places/1", json=AMSTERDAM)
    client.get("/api/display")                                   # fill the cache for both
    for key in list(_cache):                                     # make both entries stale
        saved_at, data = _cache[key]
        _cache[key] = (saved_at - 10_000, data)
    route.mock(side_effect=hanging_owm)

    start = time.monotonic()
    r = client.get("/api/display")
    elapsed = time.monotonic() - start

    assert r.status_code == 200
    assert [p["city"] for p in r.json()["places"]] == ["HANOI", "AMSTERDAM"]   # order kept
    assert elapsed < 0.9          # one after the other would be ≥ 1.0 s
