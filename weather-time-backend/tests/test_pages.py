import pytest

def test_admin_page_is_html(client):
    # TODO: GET "/" → assert status 200
    # TODO: assert "text/html" is in r.headers["content-type"]
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]