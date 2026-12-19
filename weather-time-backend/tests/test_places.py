"""Tests for the place routes: PUT/DELETE /api/places/{position}, and places in /api/settings."""
AMS = {"label": "amsterdam", "query": "amsterdam", "lat": 52.37, "lon": 4.89, "country": "NL"}
NY  = {"label": "new york",  "query": "new york",  "lat": 40.71, "lon": -74.01, "country": "US"}


def test_put_uppercases_label(client):
    """The label is stored uppercase ("amsterdam" -> "AMSTERDAM")."""
    r = client.put("/api/places/0", json=AMS)
    assert r.status_code == 200
    assert r.json()["label"] == "AMSTERDAM"


def test_put_twice_same_row(client):
    """Putting the same slot twice updates one row (same id) instead of adding a second (upsert)."""
    r1 = client.put("/api/places/0", json=AMS)
    r2 = client.put("/api/places/0", json=AMS)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]


def test_delete_empty_slot_404(client):
    """Deleting an empty slot is 404 (nothing there), not 409 (last-place rule)."""
    client.put("/api/places/0", json=AMS)
    r = client.delete("/api/places/1")
    assert r.status_code == 404


def test_delete_last_place_409(client):
    """The only remaining place can't be deleted: 409."""
    client.put("/api/places/0", json=AMS)
    r = client.delete("/api/places/0")
    assert r.status_code == 409


def test_display_no_places_503(client):
    """/api/display answers 503 while no place is configured (fresh database)."""
    # fresh db has no places
    r = client.get("/api/display")
    assert r.status_code == 503


def test_settings_lists_places_in_order(client):
    """GET /api/settings includes the places sorted by position, plus the old fields (spec §5)."""
    # Spec §5: GET /api/settings = layout/rotate/poll + places (the admin page needs both)
    client.put("/api/places/1", json=NY)
    client.put("/api/places/0", json=AMS)
    r = client.get("/api/settings")
    assert r.status_code == 200
    assert [p["position"] for p in r.json()["places"]] == [0, 1]
    assert r.json()["places"][0]["label"] == "AMSTERDAM"
    assert r.json()["layout"] == 2          # the old fields are still there
