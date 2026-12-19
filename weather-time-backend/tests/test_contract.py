"""Contract v1 guard: GET /api/display must match tools/fake_server.py key for key.

The Arduino was built against the fake server, so the real server must return the
same keys with the same JSON types (spec §2). If this test fails, the firmware breaks.
"""
import argparse
import sys
import respx
import httpx
from pathlib import Path

from fastapi.testclient import TestClient
from app.weather import WEATHER_URL

from app.main import app
from tests.test_weather import OWM_OK


# fake_server.py lives in ../tools — let Python find it
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import fake_server  # noqa: E402
from fastapi.testclient import TestClient

AMS = {"label": "amsterdam", "query": "amsterdam", "lat": 52.37, "lon": 4.89, "country": "NL"}
NY  = {"label": "new york",  "query": "new york",  "lat": 40.71, "lon": -74.01, "country": "US"}


def reference_payload() -> dict:
    """Build the fake server's payload for layout 2 with two places.

    Returns:
        The contract v1 dict from ``fake_server.build_payload``, used as the reference.
    """
    args = argparse.Namespace(layout=2, places=2, city1="AMSTERDAM", temp1=7)
    return fake_server.build_payload(args)


def test_health(client : TestClient):
    """/health answers 200 with ``{"ok": true}``."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


@respx.mock
def test_display_matches_fake_server_shape(client : TestClient):
    """/api/display has the same keys and JSON types as the fake server, top level and per place."""
    # respx intercepts ALL httpx requests inside this test, so we can fake OWM's answer
    respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=OWM_OK))

    ref = reference_payload()
    # Arrange: fresh test DB has 0 places → put 2, like the fake server's reference
    client.put("/api/places/0", json=AMS)
    client.put("/api/places/1", json=NY)
    response = client.get("/api/display")
    assert response.status_code == 200
    ours = response.json()
    assert set(ours.keys()) == set(ref.keys())
    for key in ours.keys():
        assert type(ours[key]) is type(ref[key]), key   # ", key" makes pytest print WHICH key failed
    for i in range(len(ours["places"])):
        assert set(ours["places"][i].keys()) == set(ref["places"][i].keys())
        for key in ours["places"][i].keys():
            assert type(ours["places"][i][key]) is type(ref["places"][i][key]), f"place {i} key {key}"
