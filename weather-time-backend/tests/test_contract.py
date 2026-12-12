import argparse
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

# fake_server.py lives in ../tools — let Python find it
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import fake_server  # noqa: E402

client = TestClient(app)


def reference_payload() -> dict:
    args = argparse.Namespace(layout=2, places=2, city1="AMSTERDAM", temp1=7)
    return fake_server.build_payload(args)


def test_health():
    # TODO: response = client.get(...)
    # TODO: assert the status code is 200
    # TODO: assert response.json() equals {"ok": True}
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}
    ...


def test_display_matches_fake_server_shape():
    ref = reference_payload()
    # TODO: GET /api/display, assert status 200, ours = response.json()
    # TODO: assert set(ours.keys()) == set(ref.keys())
    # TODO: for each key: assert type(ours[key]) is type(ref[key]), key
    #       (the ", key" part makes pytest print WHICH key failed)
    # TODO: same keys + types check for each place:
    #       compare ours["places"][0] with ref["places"][0]
    response = client.get("/api/display")
    assert response.status_code == 200
    ours = response.json()
    assert set(ours.keys()) == set(ref.keys())
    for key in ours.keys():
        assert type(ours[key]) is type(ref[key]), key
    for i in range(len(ours["places"])):
        assert set(ours["places"][i].keys()) == set(ref["places"][i].keys())
        for key in ours["places"][i].keys():
            assert type(ours["places"][i][key]) is type(ref["places"][i][key]), f"place {i} key {key}"