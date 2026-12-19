"""Tests for the admin web page served at ``/``."""
import pytest


def test_admin_page_is_html(client):
    """``/`` serves the admin page as HTML (status 200, content type text/html)."""
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
