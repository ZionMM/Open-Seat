"""Tests for src/routes.py."""

from datetime import datetime

import pytest

from src.data_layer import add_hangout, count_hangouts, get_upcoming_hangouts
from src.main import create_app


@pytest.fixture
def database(tmp_path):
    # A temporary file, so tests never touch the real database.
    return tmp_path / "test.db"


@pytest.fixture
def app(database):
    # A fake key, so tests never read the real .env file.
    return create_app(database, secret_key="test-key")


@pytest.fixture
def client(app):
    # The test client visits pages without starting a real server.
    return app.test_client()


@pytest.fixture
def other_client(app):
    # A second browser visiting the same app. It has its own cookies.
    return app.test_client()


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


# --- Hangout details, joining and reminders ---

JOIN_FORM = {"first_name": "Ana", "cohort": "Fall 2026"}


def spots_left(database):
    return get_upcoming_hangouts(database)[0]["spots_left"]


def test_each_card_opens_its_own_details(client):
    client.post("/host", data=VALID_FORM)
    client.post("/host", data={**VALID_FORM, "title": "Trivia"})

    page = client.get("/").text

    for hangout_id in (1, 2):
        assert page.count(f'data-opens="hangout-{hangout_id}"') == 1
        assert page.count(f'<dialog id="hangout-{hangout_id}"') == 1
    assert "Saturday, January 5 at 6:30 PM" in page
    assert "data-open-now" not in page  # Every modal starts closed.


def test_user_text_is_shown_as_text_not_html(client):
    # Without this, someone could post a hangout that runs code on the page.
    client.post("/host", data={**VALID_FORM, "title": "<script>bad()</script>"})

    page = client.get("/").text

    assert "<script>bad()" not in page
    assert "&lt;script&gt;bad()" in page


def test_joining_shows_confirmation_and_new_count(client, database):
    client.post("/host", data=VALID_FORM)

    response = client.post("/hangouts/1/join", data=JOIN_FORM, follow_redirects=True)

    assert response.status_code == 200
    assert "data-open-now" in response.text
    assert "You're in! See you there." in response.text
    assert spots_left(database) == 6


@pytest.mark.parametrize("name", JOIN_FORM)
def test_join_rejects_blank_field_and_keeps_the_other(client, database, name):
    client.post("/host", data=VALID_FORM)
    other = "cohort" if name == "first_name" else "first_name"

    response = client.post("/hangouts/1/join", data={**JOIN_FORM, name: "  "})

    assert response.status_code == 400
    assert f'id="{name}-1-error"' in response.text
    assert f'value="{JOIN_FORM[other]}"' in response.text
    assert spots_left(database) == 7


def test_join_rejects_duplicate_even_with_extra_spaces(client, other_client, database):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    response = other_client.post(
        "/hangouts/1/join", data={"first_name": " ana ", "cohort": "Fall   2026"}
    )

    assert response.status_code == 409
    assert "already joined" in response.text
    assert spots_left(database) == 6


def test_full_hangout_has_no_join_form(client, other_client, database):
    client.post("/host", data={**VALID_FORM, "max_spots": "1"})
    client.post("/hangouts/1/join", data=JOIN_FORM)

    page = other_client.get("/").text
    response = other_client.post(
        "/hangouts/1/join", data={**JOIN_FORM, "first_name": "Bo"}
    )

    assert "This hangout is full." in page
    assert 'action="/hangouts/1/join"' not in page
    assert response.status_code == 409
    assert "just filled up" in response.text
    assert spots_left(database) == 0


# The second id is too big for the database to store.
@pytest.mark.parametrize("hangout_id", [999, 10**30])
def test_missing_hangout_gives_404(client, hangout_id):
    joined = client.post(f"/hangouts/{hangout_id}/join", data=JOIN_FORM)
    reminder = client.get(f"/hangouts/{hangout_id}/reminder.ics")

    assert joined.status_code == 404
    assert "open to join" in joined.text
    assert reminder.status_code == 404


def test_reminder_is_a_calendar_file_with_an_alert(client):
    client.post(
        "/host",
        data={**VALID_FORM, "title": "Chess, tea; fun", "what_to_expect": "One\r\nTwo"},
    )

    response = client.get("/hangouts/1/reminder.ics")

    assert response.mimetype == "text/calendar"
    assert "DTSTART:29990105T183000\r\n" in response.text
    assert "TRIGGER:-PT1H\r\n" in response.text
    # Commas, semicolons and line breaks must be marked with a backslash.
    assert "SUMMARY:Chess\\, tea\\; fun\r\n" in response.text
    assert "DESCRIPTION:Host: Sam\\nOne\\nTwo\r\n" in response.text


# --- My hangouts ---

def my_section(page):
    """Return only the "My hangouts" part of the homepage."""
    return page.split("My hangouts</h2>")[1].split("Upcoming hangouts</h2>")[0]


def upcoming_section(page):
    """Return only the "Upcoming hangouts" part, without the pop-ups."""
    return page.split("Upcoming hangouts</h2>")[1].split("<dialog")[0]


def test_joined_hangout_moves_to_my_hangouts(client):
    client.post("/host", data=VALID_FORM)
    client.post("/host", data={**VALID_FORM, "title": "Trivia"})
    assert "You haven't joined any hangouts yet." in client.get("/").text

    client.post("/hangouts/1/join", data=JOIN_FORM)
    page = client.get("/").text

    assert "Chess Club" in my_section(page)
    assert "Joined" in my_section(page)
    assert "Trivia" not in my_section(page)
    assert "Trivia" in upcoming_section(page)
    assert "Chess Club" not in upcoming_section(page)
    assert "Joined" not in upcoming_section(page)
    # The pop-up says so too, instead of offering the form again.
    assert "You've joined this hangout." in page
    assert 'action="/hangouts/1/join"' not in page


def test_message_when_every_hangout_is_joined(client):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    assert "No other hangouts right now." in upcoming_section(client.get("/").text)


def test_other_browser_cannot_see_my_joins(client, other_client):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    page = other_client.get("/").text

    assert "You haven't joined any hangouts yet." in my_section(page)
    assert "Chess Club" in upcoming_section(page)
    assert "You've joined" not in page
    assert "Ana" not in page


def test_failed_joins_are_not_remembered(client, other_client):
    client.post("/host", data={**VALID_FORM, "max_spots": "1"})
    client.post("/hangouts/1/join", data=JOIN_FORM)

    blank = other_client.post("/hangouts/1/join", data={})
    duplicate = other_client.post("/hangouts/1/join", data=JOIN_FORM)
    full = other_client.post("/hangouts/1/join", data={**JOIN_FORM, "first_name": "Bo"})

    assert [blank.status_code, duplicate.status_code, full.status_code] == [400, 409, 409]
    with other_client.session_transaction() as saved:
        assert "joined_ids" not in saved


def test_session_is_permanent_and_holds_only_ids(client):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    with client.session_transaction() as saved:
        # Comparing everything proves that no name or cohort is in the cookie.
        assert dict(saved) == {"_permanent": True, "joined_ids": [1]}
    # An expiry date means the cookie survives closing the browser.
    assert client.get_cookie("session").expires is not None


def test_joined_address_does_nothing_without_joining(client):
    client.post("/host", data=VALID_FORM)

    page = client.get("/?joined=1").text

    assert "You're in!" not in page
    assert "data-open-now" not in page


def test_joining_again_in_the_same_browser_takes_no_extra_spot(client, database):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    response = client.post("/hangouts/1/join", data=JOIN_FORM, follow_redirects=True)

    assert response.status_code == 200
    assert spots_left(database) == 6
