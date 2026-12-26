"""Tests for src/routes.py."""

from src.main import create_app


def test_homepage_shows_open_seat():
    # The test client visits pages without starting a real server.
    client = create_app().test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert "<h1>Open Seat</h1>" in response.text


def test_homepage_has_labeled_theme_toggle():
    # An icon has no words, so the button needs a label for screen readers.
    client = create_app().test_client()

    page = client.get("/").text

    assert 'id="theme-toggle"' in page
    assert 'aria-label="Switch theme"' in page
    assert 'id="icon-moon"' in page
    assert 'id="icon-sun"' in page
