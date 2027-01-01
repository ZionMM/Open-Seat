"""Tests for src/routes.py."""

from datetime import datetime
from html import unescape

import pytest

from src import routes
from src.ai_client import SuggestionError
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


@pytest.mark.parametrize("address", ["/", "/host"])
def test_header_shows_logo_and_name(client, address):
    response = client.get(address)

    assert response.status_code == 200
    assert 'alt="Marcy Lab School logo"' in response.text
    assert "<span>Open Seat</span>" in response.text


def test_logo_file_can_be_loaded(client):
    assert client.get("/static/images/marcy-logo.jpeg").status_code == 200


def test_homepage_has_banner_with_host_button(client):
    page = client.get("/").text

    assert "<h1>Pull up a chair.</h1>" in page
    assert "Meet fellows outside your cohort. Come solo, newcomers welcome." in page
    assert 'href="/host">+ Host a hangout</a>' in page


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
        category="games",
    )

    page = client.get("/").text

    assert "Chess Club" in page
    assert "Jan 5 at 6:30 PM" in page
    assert "Room 204" in page
    assert "7 open seats" in page
    assert "Sam" in page
    assert "Beginners welcome" in page


def test_homepage_shows_message_when_no_hangouts(client):
    page = client.get("/").text

    assert "No hangouts yet. Check back soon!" in page


# --- Hosting a hangout ---

VALID_FORM = {
    "title": "Chess Club",
    "category": "games",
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
    assert "7 open seats" in response.text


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
        elif name == "category":
            assert f'value="{value}" selected' in page
        elif name != "title":
            assert f'value="{value}"' in page


# --- Hangout details, joining and reminders ---

JOIN_FORM = {"first_name": "Ana", "cohort": routes.COHORTS[0]}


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
    # The dropdown marks the kept choice as "selected".
    kept = f'value="{JOIN_FORM[other]}"' + (" selected" if other == "cohort" else "")
    assert kept in response.text
    assert spots_left(database) == 7


def test_join_rejects_duplicate_even_with_extra_spaces(client, other_client, database):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    response = other_client.post(
        "/hangouts/1/join", data={**JOIN_FORM, "first_name": "  ana "}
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
    empty_message = "You haven't joined any hangouts yet. There's a seat waiting below."
    assert empty_message in client.get("/").text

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


# --- Help me host ---

SUGGESTION = {"title": "Chill Games", "what_to_expect": "Welcome! We play and chat."}
AI_FAILED = "Couldn't get ideas right now. You can still fill in the form yourself."


@pytest.fixture
def ai_calls(monkeypatch):
    """Replace the AI with a fake, and return a list of what it was sent."""
    calls = []

    def fake_suggest(*args, **options):
        calls.append((args, options))
        return SUGGESTION

    monkeypatch.setattr(routes, "suggest_hangout", fake_suggest)
    return calls


def test_suggestion_fills_two_fields_and_keeps_the_rest(client, database, ai_calls):
    form = {**VALID_FORM, "idea": "board games"}

    response = client.post("/host/suggest", data=form)

    assert response.status_code == 200
    assert 'value="Chill Games"' in response.text
    assert ">Welcome! We play and chat.</textarea>" in response.text
    assert ">board games</textarea>" in response.text
    for name in ("starts_at", "place", "max_spots", "host"):
        assert f'value="{VALID_FORM[name]}"' in response.text
    assert 'value="games" selected' in response.text
    assert count_hangouts(database) == 0  # It must never post the hangout.


def test_suggestion_works_with_other_fields_empty(client, ai_calls):
    response = client.post("/host/suggest", data={"idea": "board games"})

    assert response.status_code == 200
    assert 'value="Chill Games"' in response.text
    assert "isn't posted yet" not in response.text


def test_only_the_idea_is_sent_to_the_ai(client, ai_calls):
    client.post(
        "/host/suggest",
        data={**VALID_FORM, "host": "Zelda", "cohort": "F99", "idea": "board games"},
    )

    # The app in these tests has no Gemini key, so the second value is None.
    assert ai_calls == [
        (("board games", None), {"title_limit": 80, "what_to_expect_limit": 500})
    ]


def test_ai_failure_keeps_the_form_working(client, database, monkeypatch):
    def failing_suggest(*args, **options):
        raise SuggestionError

    monkeypatch.setattr(routes, "suggest_hangout", failing_suggest)
    form = {**VALID_FORM, "idea": "board games"}

    response = client.post("/host/suggest", data=form)

    assert response.status_code == 502
    assert AI_FAILED in unescape(response.text)  # Turns &#39; back into '.
    assert 'value="Chess Club"' in response.text
    assert ">Beginners welcome</textarea>" in response.text
    # The same form can still be posted.
    assert client.post("/host", data=form).status_code == 302
    assert count_hangouts(database) == 1


def test_missing_gemini_key_shows_friendly_message(client):
    # No fake here: the real code must stop before contacting Gemini.
    response = client.post("/host/suggest", data={"idea": "board games"})

    assert response.status_code == 502
    assert AI_FAILED in unescape(response.text)  # Turns &#39; back into '.


@pytest.mark.parametrize("idea", ["", "   ", "x" * 201])
def test_bad_idea_never_reaches_the_ai(client, ai_calls, idea):
    response = client.post("/host/suggest", data={**VALID_FORM, "idea": idea})

    assert response.status_code == 400
    assert 'id="idea-error"' in response.text
    assert 'value="Chess Club"' in response.text
    assert ai_calls == []


def test_idea_at_the_limit_is_accepted(client, ai_calls):
    response = client.post("/host/suggest", data={"idea": "x" * 200})

    assert response.status_code == 200


@pytest.mark.parametrize(
    "name, limit",
    [("title", 80), ("place", 80), ("host", 30), ("what_to_expect", 500)],
)
def test_length_limits_when_posting(client, database, name, limit):
    too_long = client.post("/host", data={**VALID_FORM, name: "x" * (limit + 1)})

    assert too_long.status_code == 400
    assert f"{limit} characters or fewer" in too_long.text
    assert count_hangouts(database) == 0

    at_limit = client.post("/host", data={**VALID_FORM, name: "x" * limit})

    assert at_limit.status_code == 302
    assert count_hangouts(database) == 1


def test_line_breaks_count_as_one_character(client):
    # 251 letters and 249 line breaks: 500 to the browser, but sent as 749.
    text = "x\r\n" * 249 + "xx"

    response = client.post("/host", data={**VALID_FORM, "what_to_expect": text})

    assert response.status_code == 302


def test_form_has_the_same_limits_in_html(client):
    page = client.get("/host").text

    limits = {"idea": 200, "title": 80, "place": 80, "host": 30, "what_to_expect": 500}
    for name, limit in limits.items():
        tag = page.split(f'id="{name}"')[1].split(">")[0]
        assert f'maxlength="{limit}"' in tag


# --- Join form: name limit and cohort dropdown ---

def test_join_name_limit(client, database):
    client.post("/host", data=VALID_FORM)
    assert 'name="first_name" value="" maxlength="30"' in client.get("/").text

    too_long = client.post("/hangouts/1/join", data={**JOIN_FORM, "first_name": "x" * 31})

    assert too_long.status_code == 400
    assert "Keep this to 30 characters or fewer." in too_long.text
    assert spots_left(database) == 7

    at_limit = client.post("/hangouts/1/join", data={**JOIN_FORM, "first_name": "x" * 30})

    assert at_limit.status_code == 302
    assert spots_left(database) == 6


def test_dropdown_lists_every_cohort(client):
    client.post("/host", data=VALID_FORM)

    page = client.get("/").text

    assert '<option value="">Choose your cohort</option>' in page
    for cohort in routes.COHORTS:
        assert f">{cohort}</option>" in page


@pytest.mark.parametrize("cohort", routes.COHORTS)
def test_every_listed_cohort_can_join(client, cohort):
    client.post("/host", data=VALID_FORM)

    response = client.post("/hangouts/1/join", data={**JOIN_FORM, "cohort": cohort})

    assert response.status_code == 302


@pytest.mark.parametrize("cohort", ["", "Cohort Z", "allagi"])
def test_unlisted_cohort_is_rejected(client, database, cohort):
    # The dropdown can't send these, but someone could skip the page.
    client.post("/host", data=VALID_FORM)

    response = client.post("/hangouts/1/join", data={**JOIN_FORM, "cohort": cohort})

    assert response.status_code == 400
    assert "Please choose your cohort from the list." in response.text
    assert spots_left(database) == 7


def test_cohort_names_are_30_characters_or_fewer():
    assert all(1 <= len(cohort) <= 30 for cohort in routes.COHORTS)


# --- Seats on the cards ---

@pytest.mark.parametrize(
    "spots, dots, words",
    [("1", 1, "1 open seat<"), ("7", 7, "7 open seats<"), ("12", 10, "12 open seats<")],
)
def test_card_shows_a_dot_per_open_seat_up_to_10(client, spots, dots, words):
    client.post("/host", data={**VALID_FORM, "max_spots": spots})

    section = upcoming_section(client.get("/").text)

    assert section.count('class="dot"') == dots
    assert words in section
    assert ">Save me a seat</button>" in section


def test_full_card_says_full(client, other_client):
    client.post("/host", data={**VALID_FORM, "max_spots": "1"})
    client.post("/hangouts/1/join", data=JOIN_FORM)

    section = upcoming_section(other_client.get("/").text)

    assert ">Full</p>" in section
    assert 'class="dot"' not in section
    assert "Save me a seat" not in section
    assert ">See details</button>" in section


def test_joined_card_says_joined(client):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    section = my_section(client.get("/").text)

    assert ">Joined</p>" in section
    assert "Save me a seat" not in section
    assert ">See details</button>" in section


# --- Category tags and filter ---

@pytest.mark.parametrize("category", routes.CATEGORIES)
def test_each_category_can_be_saved_and_shows_its_tag(client, category):
    client.post("/host", data={**VALID_FORM, "category": category})

    page = client.get("/").text

    # Once on the card and once in the pop-up.
    assert page.count(f'<p class="tag">{category.capitalize()}</p>') == 2


@pytest.mark.parametrize("category", ["", "sports", "Games"])
def test_unlisted_category_is_rejected(client, database, category):
    response = client.post("/host", data={**VALID_FORM, "category": category})

    assert response.status_code == 400
    assert "Please choose a category from the list." in response.text
    assert count_hangouts(database) == 0


def test_filter_shows_only_matching_hangouts(client):
    client.post("/host", data=VALID_FORM)
    client.post("/host", data={**VALID_FORM, "title": "Tacos", "category": "food"})

    section = upcoming_section(client.get("/?category=food").text)

    assert "Tacos" in section
    assert "Chess Club" not in section
    # The chosen filter is marked, and it's the only one.
    assert section.count("aria-current") == 1
    assert 'aria-current="true">Food</a>' in section


def test_filter_never_hides_my_hangouts(client):
    client.post("/host", data=VALID_FORM)
    client.post("/hangouts/1/join", data=JOIN_FORM)

    page = client.get("/?category=food").text

    assert "Chess Club" in my_section(page)


def test_empty_category_shows_message(client):
    client.post("/host", data=VALID_FORM)

    section = upcoming_section(client.get("/?category=food").text)

    assert 'No hangouts under "Food" right now.' in section
    assert "Chess Club" not in section


@pytest.mark.parametrize("address", ["/", "/?category=", "/?category=sports"])
def test_no_or_unknown_category_shows_everything(client, address):
    client.post("/host", data=VALID_FORM)
    client.post("/host", data={**VALID_FORM, "title": "Tacos", "category": "food"})

    section = upcoming_section(client.get(address).text)

    assert "Chess Club" in section
    assert "Tacos" in section
    assert 'aria-current="true">All</a>' in section
