"""Tests for src/routes.py."""

from datetime import datetime

import pytest

from src.data_layer import add_hangout
from src.main import create_app


@pytest.fixture
def database(tmp_path):
    # A temporary file, so tests never touch the real database.
    return tmp_path / "test.db"


@pytest.fixture
def client(database):
    # The test client visits pages without starting a real server.
    return create_app(database).test_client()


def test_homepage_shows_open_seat(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "<h1>Open Seat</h1>" in response.text


def test_homepage_has_labeled_theme_toggle(client):
    # An icon has no words, so the button needs a label for screen readers.
    page = client.get("/").text

    assert 'id="theme-toggle"' in page
    assert 'aria-label="Switch theme"' in page
    assert 'id="icon-moon"' in page
    assert 'id="icon-sun"' in page


def test_homepage_shows_all_hangout_details(client, database):
    # A year far in the future, so this test doesn't expire.
    add_hangout(
        database,
        title="Chess Club",
        starts_at=datetime(2999, 1, 5, 18, 30),
        place="Room 204",
        max_spots=7,
        host="Sam",
        what_to_expect="Beginners welcome",
    )

    page = client.get("/").text

    assert "Chess Club" in page
    assert "Jan 5 at 6:30 PM" in page
    assert "Room 204" in page
    assert "<dt>Spots left</dt><dd>7</dd>" in page
    assert "Sam" in page
    assert "Beginners welcome" in page


def test_homepage_shows_message_when_no_hangouts(client):
    page = client.get("/").text

    assert "No hangouts yet. Check back soon!" in page
