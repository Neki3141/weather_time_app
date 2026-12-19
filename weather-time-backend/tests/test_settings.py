"""Tests for GET/PATCH /api/settings (layout, rotate, poll)."""


def test_settings_defaults(client):
    """A fresh database has the default layout 2."""
    r = client.get("/api/settings")
    assert r.status_code == 200
    assert r.json()["layout"] == 2


def test_patch_layout(client):
    """PATCH changes only the field sent: layout becomes 1, rotate stays 8 (partial update)."""
    response = client.patch("/api/settings", json={"layout": 1})
    assert response.status_code == 200
    response = client.get("/api/settings")
    assert response.status_code == 200
    assert response.json()["layout"] == 1
    assert response.json()["rotate"] == 8


def test_patch_bad_layout(client):
    """An invalid layout (5) gets 422 and changes nothing: layout is still 2."""
    response = client.patch("/api/settings", json={"layout": 5})
    assert response.status_code == 422
    response = client.get("/api/settings")
    assert response.status_code == 200
    assert response.json()["layout"] == 2
