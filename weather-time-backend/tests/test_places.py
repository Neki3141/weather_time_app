AMS = {"label": "amsterdam", "query": "amsterdam", "lat": 52.37, "lon": 4.89, "country": "NL"}
NY  = {"label": "new york",  "query": "new york",  "lat": 40.71, "lon": -74.01, "country": "US"}


def test_put_uppercases_label(client):
    r = client.put("/api/places/0", json=AMS)
    assert r.status_code == 200
    assert r.json()["label"] == "AMSTERDAM"


def test_put_twice_same_row(client):
    # Act: PUT AMS to slot 0, remember r.json()["id"]
    # Act: PUT AMS to slot 0 again
    # Assert: same id both times   (upsert: replace, not a 2nd row)
    r1 = client.put("/api/places/0", json=AMS)
    r2 = client.put("/api/places/0", json=AMS)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]
    ...


def test_delete_empty_slot_404(client):
    # Arrange: PUT AMS to slot 0          (slot 1 stays empty)
    # Act:     DELETE /api/places/1
    # Assert:  404   (not 409! remember why?)
    client.put("/api/places/0", json=AMS)
    r = client.delete("/api/places/1")
    assert r.status_code == 404
    ...


def test_delete_last_place_409(client):
    # Arrange: PUT AMS to slot 0          (the only place)
    # Act:     DELETE /api/places/0
    # Assert:  409
    client.put("/api/places/0", json=AMS)
    r = client.delete("/api/places/0")
    assert r.status_code == 409
    ...


def test_display_no_places_503(client):
    # fresh db has no places
    # Act:    GET /api/display
    # Assert: 503
    r = client.get("/api/display")
    assert r.status_code == 503
    ...

def test_settings_lists_places_in_order(client):
    # Spec §5: GET /api/settings = layout/rotate/poll + places (the admin page needs both)
    client.put("/api/places/1", json=NY)
    client.put("/api/places/0", json=AMS)
    r = client.get("/api/settings")
    assert r.status_code == 200
    assert [p["position"] for p in r.json()["places"]] == [0, 1]
    assert r.json()["places"][0]["label"] == "AMSTERDAM"
    assert r.json()["layout"] == 2          # the old fields are still there
