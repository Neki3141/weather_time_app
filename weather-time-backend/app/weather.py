"""Weather and city search from OpenWeatherMap (OWM), shaped for contract v1 (spec §6).

* ``geocode``: city name -> candidate places (for GET /api/places/search).
* ``get_weather``: lat/lon -> contract v1 weather fields, through an in-memory TTL
  cache, serving stale data when OWM is down (for GET /api/display).
* ``map_status`` / ``to_contract``: turn OWM's JSON into what the OLED shows.

Needs ``OWM_API_KEY`` in ``.env``. Tests mock OWM with respx; they never call it.
"""
import asyncio
import httpx
from fastapi import HTTPException
from app.config import settings
import time
import logging

# Weather cache: (lat, lon) -> (saved_at from time.monotonic(), contract weather dict).
# Lives in memory only: empty again after every server restart.
_cache: dict[tuple[float, float], tuple[float, dict]] = {}
logger = logging.getLogger(__name__)


GEO_URL = "https://api.openweathermap.org/geo/1.0/direct"
WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"

# OWM "main" values that all show as FOG on the OLED.
FOG_WORDS = {"Mist", "Fog", "Haze", "Smoke", "Dust"}

CACHE_MAX_SIZE = 10  # optional: limit cache size to 10 entries


async def geocode(q: str) -> list[dict]:
    """Search OWM's Geocoding API for a city name (spec §6).

    Args:
        q: City name as typed, e.g. "ho chi minh". httpx escapes it for the URL.

    Returns:
        Up to 5 candidates, each ``{"name", "country", "lat", "lon"}`` — country is a
        two-letter code, lat/lon in degrees. Empty list if nothing matched.

    Raises:
        HTTPException: 502 "geocoding failed" if OWM can't be reached, times out (5 s),
            or answers with a status other than 200 (e.g. 401 for a bad API key).

    Note:
        Not cached: every call goes to OWM. Failures are logged at error level.
    """
    # These parameters for sending the GET request to the OpenWeatherMap geocoding API (like curl)
    # curl "https://api.openweathermap.org/geo/1.0/direct?q=amsterdam&limit=5&appid=API_KEY"
    params = {
        "q": q,
        "limit": 5,
        "appid": settings.owm_api_key
    }
    async with httpx.AsyncClient(timeout=5) as client:
        try:
            r = await client.get(GEO_URL, params=params)
        except httpx.HTTPError:
            logger.warning("geocode: OWM request failed for query=%s", q)
            raise HTTPException(status_code=502, detail="geocoding failed")
        if r.status_code != 200:
            logger.warning("geocode: OWM returned %s for query=%s", r.status_code, q)
            raise HTTPException(status_code=502, detail="geocoding failed")
    data = r.json()
    return [{"name": item["name"],
             "country": item["country"],
             "lat": item["lat"],
             "lon": item["lon"]} for item in data]


def map_status(main: str, icon: str) -> str:
    """Turn OWM's ``weather[0].main`` into the short status word the OLED shows (spec §6).

    Args:
        main: OWM condition group, e.g. "Clear", "Clouds", "Rain", "Mist".
        icon: OWM icon code, e.g. "01d"; the last letter is "d" (day) or "n" (night).

    Returns:
        "SUNNY" (Clear by day), "CLEAR" (Clear at night), "CLOUDY", "RAIN", "DRIZZLE",
        "STORM" (Thunderstorm), "SNOW", "FOG" (Mist/Fog/Haze/Smoke/Dust), or for
        anything else ``main`` uppercased and cut to 8 characters.

    Example:
        ``map_status("Clear", "01n")`` -> ``"CLEAR"``;
        ``map_status("Tornado", "50d")`` -> ``"TORNADO"``.
    """
    match main:
        case "Clear":
            return "SUNNY" if icon.endswith("d") else "CLEAR"
        case "Clouds":
            return "CLOUDY"
        case "Rain":
            return "RAIN"
        case "Drizzle":
            return "DRIZZLE"
        case "Thunderstorm":
            return "STORM"
        case "Snow":
            return "SNOW"
    if main in FOG_WORDS:
        return "FOG"
    return main.upper()[:8]


def to_contract(owm: dict) -> dict:
    """Convert OWM's current-weather JSON into contract v1 weather fields.

    Args:
        owm: Parsed JSON from ``/data/2.5/weather`` requested with ``units=metric``.

    Returns:
        ``{"tz", "temp", "hi", "lo", "hum", "icon", "status"}`` — no ``city``; the
        caller adds the label. ``tz`` is the UTC offset in seconds; temperatures are °C
        rounded to int; ``hum`` is %; ``status`` comes from ``map_status``.

    Raises:
        KeyError: If a field is missing from ``owm``.
    """
    return {
        "tz": owm["timezone"],
        "temp": round(owm["main"]["temp"]),
        "hi": round(owm["main"]["temp_max"]),
        "lo": round(owm["main"]["temp_min"]),
        "hum": owm["main"]["humidity"],
        "icon": owm["weather"][0]["icon"],
        "status": map_status(owm["weather"][0]["main"], owm["weather"][0]["icon"])
    }


# curl "https://api.openweathermap.org/data/2.5/weather?lat=52.37&lon=4.90&units=metric&appid=API_KEY"
# This function use to_contract to reformat data from OWM API to match the contract v1 weather fields.
# It fetches the current weather for a given latitude and longitude, and raises an HTTPException with status code 502 if the OpenWeatherMap API fails to respond correctly.
async def fetch_weather(lat: float, lon: float) -> dict:
    """Fetch current weather for one place from OWM, without the cache.

    Args:
        lat: Latitude in degrees, -90..90.
        lon: Longitude in degrees, -180..180.

    Returns:
        Contract v1 weather fields, see ``to_contract``.

    Raises:
        HTTPException: 502 "weather fetch failed" if OWM can't be reached, takes longer
            than ``OWM_TIMEOUT_SECONDS`` in total, or answers with a status other than
            200. Logged at warning level.
        KeyError: If OWM answers 200 with JSON that lacks an expected field.

    Note:
        ``units=metric`` makes OWM send °C; without it you get Kelvin (7 °C -> 280).

        httpx's own ``timeout`` counts each phase (connect, read, ...) separately, so a
        call can last longer than it. ``asyncio.timeout`` is a hard limit on the total,
        which the Arduino's 3 s budget needs (see ``Settings.owm_timeout_seconds``).
    """
    params = {
        "lat": lat,
        "lon": lon,
        "units": "metric",
        "appid": settings.owm_api_key
    }
    timeout = settings.owm_timeout_seconds
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            # Hard total limit: when it runs out, the request is cancelled → TimeoutError.
            async with asyncio.timeout(timeout):
                r = await client.get(WEATHER_URL, params=params)
        except (httpx.HTTPError, TimeoutError):   # TimeoutError is NOT an httpx.HTTPError
            logger.warning("fetch_weather: OWM request failed for lat=%s, lon=%s", lat, lon)
            raise HTTPException(status_code=502, detail="weather fetch failed")
        if r.status_code != 200:
            logger.warning("fetch_weather: OWM returned %s for lat=%s, lon=%s", r.status_code, lat, lon)
            raise HTTPException(status_code=502, detail="weather fetch failed")
    return to_contract(r.json())


async def get_weather(lat: float, lon: float) -> dict:
    """Return the weather for one place, using the TTL cache (spec §6: cache + failure).

    1. Fresh cache entry (younger than ``WEATHER_CACHE_SECONDS``): returned, no network.
    2. Otherwise OWM is asked. On success the result is cached and returned.
    3. If OWM fails but an old entry exists, the old entry is returned (stale data
       beats a blank screen) and a warning is logged.

    Args:
        lat: Latitude in degrees, -90..90. Part of the cache key, so the exact same
            float must be used to hit the cache.
        lon: Longitude in degrees, -180..180. Also part of the cache key.

    Returns:
        Contract v1 weather fields, see ``to_contract``.

    Raises:
        HTTPException: 503 "weather unavailable" if OWM fails and nothing is cached
            for this place.

    Note:
        Stale data has no age limit: it is served for as long as OWM stays down.
        The cache keeps at most ``CACHE_MAX_SIZE`` places; adding one more evicts the
        entry with the oldest save time.
    """
    key = (lat, lon)
    now = time.monotonic()

    cached = _cache.get(key)
    if cached and now - cached[0] < settings.weather_cache_seconds:
        return cached[1]
    try:
        data = await fetch_weather(lat, lon)
    except HTTPException:
        if cached:
            logger.warning("serving stale weather for lat=%s, lon=%s (age %d s)", lat, lon, now - cached[0])
            return cached[1]
        else:
            logger.error("weather unavailable for lat=%s, lon=%s", lat, lon)
            raise HTTPException(503, "weather unavailable")
    _cache.pop(key, None)  # remove old cache entry if it exists
    _cache[key] = (now, data)
    if(len(_cache) > CACHE_MAX_SIZE):  # optional: limit cache size to 10 entries
        oldest_key = min(_cache, key=lambda k: _cache[k][0])
        _cache.pop(oldest_key)
    return data
