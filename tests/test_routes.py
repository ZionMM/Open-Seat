"""Tests for src/routes.py."""

from datetime import datetime

import pytest

from src.data_layer import add_hangout, count_hangouts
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


# --- Hosting a hangout ---

VALID_FORM = {
    "title": "Chess Club",
    "starts_at": "2999-01-05T18:30",
    "place": "Room 204",
    "max_spots": "7",
    "host": "Sam",
    "what_to_expect": "Beginners welcome",
}


def test_host_form_has_every_field(client):
    response = client.get("/host")

    assert response.status_code == 200
    for name in VALID_FORM:
        assert f'name="{name}"' in response.text


def test_valid_hangout_is_saved_and_shown(client):
    # follow_redirects goes to the homepage, like a browser would.
    response = client.post("/host", data=VALID_FORM, follow_redirects=True)

    assert response.request.path == "/"
    assert "Chess Club" in response.text
    assert "Jan 5 at 6:30 PM" in response.text
    assert "<dt>Spots left</dt><dd>7</dd>" in response.text


# parametrize runs the same test once for each value in the list.
@pytest.mark.parametrize("name", VALID_FORM)
def test_blank_field_is_rejected(client, database, name):
    response = client.post("/host", data={**VALID_FORM, name: "   "})

    assert response.status_code == 400
    assert f'id="{name}-error"' in response.text
    assert count_hangouts(database) == 0


@pytest.mark.parametrize("starts_at", ["2020-01-05T18:30", "2999-02-30T18:30", "soon"])
def test_bad_date_is_rejected(client, database, starts_at):
    response = client.post("/host", data={**VALID_FORM, "starts_at": starts_at})

    assert response.status_code == 400
    assert "Pick a date and time in the future." in response.text
    assert count_hangouts(database) == 0


@pytest.mark.parametrize("max_spots", ["0", "-1", "2.5", "abc", "101"])
def test_bad_max_spots_is_rejected(client, database, max_spots):
    response = client.post("/host", data={**VALID_FORM, "max_spots": max_spots})

    assert response.status_code == 400
    assert "Enter a whole number from 1 to 100." in response.text
    assert count_hangouts(database) == 0


def test_form_keeps_what_was_typed_after_an_error(client):
    page = client.post("/host", data={**VALID_FORM, "title": ""}).text

    for name, value in VALID_FORM.items():
        if name == "what_to_expect":
            assert f">{value}</textarea>" in page
        elif name != "title":
            assert f'value="{value}"' in page
