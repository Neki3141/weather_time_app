

def test_settings_defaults(client):
    r = client.get("/api/settings")
    assert r.status_code == 200
    assert r.json()["layout"] == 2
    ...

def test_patch_layout(client):
    # Act: PATCH /api/settings with json={"layout": 1}
    #      hint: client.patch("/api/settings", json={...})
    # Assert: status 200
    # Act: GET /api/settings
    # Assert: layout is 1  AND  rotate is still 8   (partial update didn't touch it)
    response = client.patch("/api/settings", json={"layout": 1})
    assert response.status_code == 200
    response = client.get("/api/settings")
    assert response.status_code == 200
    assert response.json()["layout"] == 1
    assert response.json()["rotate"] == 8
    ...

def test_patch_bad_layout(client):
    # Act: PATCH with {"layout": 5}
    # Assert: status 422
    # Assert: GET /api/settings still shows layout 2   (bad request changed nothing)
    response = client.patch("/api/settings", json={"layout": 5})
    assert response.status_code == 422
    response = client.get("/api/settings")
    assert response.status_code == 200
    assert response.json()["layout"] == 2
    ...
    