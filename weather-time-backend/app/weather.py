import httpx
from fastapi import HTTPException
from app.config import settings
import time
import logging

_cache: dict[tuple[float, float], tuple[float, dict]] = {}
logger = logging.getLogger(__name__)


GEO_URL = "https://api.openweathermap.org/geo/1.0/direct"
WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"

FOG_WORDS = {"Mist", "Fog", "Haze", "Smoke", "Dust"}

CACHE_MAX_SIZE = 10  # optional: limit cache size to 100 entries

async def geocode(q: str) -> list[dict]:
    """City name -> up to 5 candidates: [{name, country, lat, lon}, ...]. Spec §6."""
    # TODO 1: build the query params as a dict:
    #         q, limit=5, appid=settings.owm_api_key
    #         (httpx turns a dict into ?q=...&limit=5&appid=... for you, with
    #          correct escaping, so "ho chi minh" works)
    # TODO 2: open a client and send the GET:
    #         async with httpx.AsyncClient(timeout=5) as client:
    #             r = await client.get(GEO_URL, params=...)
    # TODO 3: if r.status_code != 200 → raise HTTPException(502, "geocoding failed")
    #         (502 Bad Gateway = "the server *behind* me failed", not your fault, not mine)
    # TODO 4: data = r.json()  → a list of dicts
    #         return only the 4 fields we need, for each item:
    #         {"name": ..., "country": ..., "lat": ..., "lon": ...}
    #         (a list comprehension again)
    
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
            logger.error(f"geocode: OWM request failed for query={q}")
            raise HTTPException(status_code=502, detail="geocoding failed")
        if r.status_code != 200:
            logger.error(f"geocode: OWM returned {r.status_code} for query={q}")
            raise HTTPException(status_code=502, detail="geocoding failed")
    data = r.json()
    return [{"name": item["name"], 
             "country": item["country"], 
             "lat": item["lat"], 
             "lon": item["lon"]} for item in data]


def map_status(main: str, icon: str) -> str:
    """OWM weather[0].main -> the short word the OLED shows. Spec §6 table."""
    # TODO 1: "Clear"  -> "SUNNY" if icon ends with "d", else "CLEAR"
    #         hint: icon.endswith("d")
    # TODO 2: Clouds -> CLOUDY, Rain -> RAIN, Drizzle -> DRIZZLE,
    #         Thunderstorm -> STORM, Snow -> SNOW
    #         hint: a dict {"Clouds": "CLOUDY", ...} + .get() is shorter than many ifs
    # TODO 3: anything in FOG_WORDS -> "FOG"
    # TODO 4: anything else -> main.upper()[:8]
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
    ...


def to_contract(owm: dict) -> dict:
    """OWM /data/2.5/weather JSON -> contract v1 weather fields (no city)."""
    # TODO: return {"tz": ..., "temp": ..., "hi": ..., "lo": ..., "hum": ..., "icon": ..., "status": ...}
    #   tz   <- owm["timezone"]
    #   temp <- owm["main"]["temp"]       rounded to int
    #   hi   <- owm["main"]["temp_max"]   rounded to int
    #   lo   <- owm["main"]["temp_min"]   rounded to int
    #   hum  <- owm["main"]["humidity"]
    #   icon <- owm["weather"][0]["icon"]
    #   status <- map_status(owm["weather"][0]["main"], <the icon>)
    return {
        "tz": owm["timezone"],
        "temp": round(owm["main"]["temp"]),
        "hi": round(owm["main"]["temp_max"]),
        "lo": round(owm["main"]["temp_min"]),
        "hum": owm["main"]["humidity"],
        "icon": owm["weather"][0]["icon"],
        "status": map_status(owm["weather"][0]["main"], owm["weather"][0]["icon"])
    }
    ...

# curl "https://api.openweathermap.org/data/2.5/weather?lat=52.37&lon=4.90&units=metric&appid=API_KEY"
# This function use to_contract to reformat data from OWM API to match the contract v1 weather fields. 
# It fetches the current weather for a given latitude and longitude, and raises an HTTPException with status code 502 if the OpenWeatherMap API fails to respond correctly.
async def fetch_weather(lat: float, lon: float) -> dict:
    """Current weather for one place, in contract shape. Raises 502 if OWM fails."""
    # TODO 1: params: lat, lon, units="metric", appid=...
    #         (units=metric -> °C. Without it OWM sends Kelvin: 7 °C would be 280!)
    # TODO 2: same pattern as geocode: try/except httpx.HTTPError + status check -> 502
    # TODO 3: return to_contract(r.json())
    params = {
        "lat": lat,
        "lon": lon,
        "units": "metric",
        "appid": settings.owm_api_key
    }
    async with httpx.AsyncClient(timeout=5) as client:
        try:
            r = await client.get(WEATHER_URL, params=params)
        except httpx.HTTPError:
            logger.error(f"fetch_weather: OWM request failed for lat={lat}, lon={lon}")
            raise HTTPException(status_code=502, detail="weather fetch failed")
        if r.status_code != 200:
            logger.error(f"fetch_weather: OWM returned {r.status_code} for lat={lat}, lon={lon}")
            raise HTTPException(status_code=502, detail="weather fetch failed")
    return to_contract(r.json())


async def get_weather(lat: float, lon: float) -> dict:
    """Weather for one place, through the TTL cache. Spec §6 (cache + failure)."""
    key = (lat, lon)
    now = time.monotonic()

    # TODO 1: look up the key.  hint: cached = _cache.get(key)   → None, or (saved_at, data)
    # TODO 2: cache hit: if cached exists AND now - saved_at < settings.weather_cache_seconds
    #         → return the data (no network!)
    # TODO 3: cache miss: try:
    #             data = await fetch_weather(lat, lon)
    #         except HTTPException:            ← fetch_weather turns every OWM failure into this
    # TODO 4: if cached exists → return the OLD data   (serve stale)
    #                     else            → raise HTTPException(503, "weather unavailable")
    # TODO 5: success → save it: _cache[key] = (now, data), then return data
    cached = _cache.get(key)
    if cached and now - cached[0] < settings.weather_cache_seconds:
        return cached[1]
    try:
        data = await fetch_weather(lat, lon)
    except HTTPException:
        if cached:
            # TODO: logger.warning("serving stale weather for lat=%s, lon=%s (age %d s)", ...)
            logger.warning("serving stale weather for lat=%s, lon=%s (age %d s)", lat, lon, now - cached[0])
            return cached[1]
        else:
            logger.error("weather unavailable for lat=%s, lon=%s", lat, lon)
            raise HTTPException(503, "weather unavailable")
    _cache.pop(key, None)  # remove old cache entry if it exists
    _cache[key] = (now, data)
    if(len(_cache) > CACHE_MAX_SIZE):  # optional: limit cache size to 100 entries
        oldest_key = min(_cache, key=lambda k: _cache[k][0])
        _cache.pop(oldest_key)
    return data