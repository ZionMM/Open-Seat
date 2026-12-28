"""Routes: the Flask endpoints."""

from datetime import datetime, timezone

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from src.ai_client import SuggestionError, suggest_hangout
from src.data_layer import add_hangout, get_upcoming_hangouts, join_hangout

# A blueprint is a group of routes that main.py connects to the app.
pages = Blueprint("pages", __name__)

MAX_SPOTS_LIMIT = 100

# The most characters allowed. The templates use these numbers too.
IDEA_LIMIT = 200
TITLE_LIMIT = 80
WHAT_TO_EXPECT_LIMIT = 500
PLACE_LIMIT = 80
NAME_LIMIT = 30

# The choices in the cohort dropdown. To add a cohort, add a line here.
COHORTS = [
    "Cohort A - Allagi",
    "Cohort B - Tellos",
]

# The choices in the category dropdown and the homepage filter.
CATEGORIES = ["games", "study", "food", "other"]

# Each field on the host form, and the message shown when it has a problem.
HOST_FORM_ERRORS = {
    "title": "Please add a title.",
    "category": "Please choose a category from the list.",
    "starts_at": "Pick a date and time in the future.",
    "place": "Please add a place.",
    "max_spots": f"Enter a whole number from 1 to {MAX_SPOTS_LIMIT}.",
    "host": "Please add your first name.",
    "what_to_expect": "Please say what to expect.",
}

JOIN_FORM_ERRORS = {
    "first_name": "Please add your first name.",
    "cohort": "Please choose your cohort from the list.",
}


@pages.app_template_filter("friendly_time")
def friendly_time(moment):
    """Turn a datetime into text like "Tue, Jan 5 at 6:00 PM" for templates."""
    return f"{moment:%a, %b} {moment.day} at {clock_time(moment)}"


@pages.app_template_filter("full_time")
def full_time(moment):
    """Turn a datetime into text like "Tuesday, January 5 at 6:00 PM"."""
    return f"{moment:%A, %B} {moment.day} at {clock_time(moment)}"


def clock_time(moment):
    """Turn a datetime into text like "6:00 PM"."""
    hour = moment.hour % 12 or 12  # 0 and 12 both show as 12.
    return f"{hour}:{moment:%M %p}"


@pages.get("/")
def home():
    """Show the homepage with upcoming hangouts."""
    # After someone joins, the address is /?joined=3, which reopens hangout 3.
    joined_id = request.args.get("joined", type=int)
    if joined_id not in get_joined_ids():
        joined_id = None  # This browser didn't join it, so ignore the address.
    # /?category=games shows only games. Anything not on the list shows them all.
    category = request.args.get("category")
    if category not in CATEGORIES:
        category = None
    return render_home(open_id=joined_id, just_joined=True, category=category)


@pages.post("/hangouts/<int:hangout_id>/join")
def join(hangout_id):
    """Join a hangout, or reopen its details with an error message."""
    if find_upcoming(hangout_id) is None:
        return render_home(notice="Sorry, that hangout isn't open to join."), 404
    if hangout_id in get_joined_ids():
        # Already joined here, for example by double-clicking the Join button.
        return redirect(url_for("pages.home", joined=hangout_id))

    # split and join turn "  Mary   Ann " into "Mary Ann".
    values = {
        name: " ".join(request.form.get(name, "").split()) for name in JOIN_FORM_ERRORS
    }
    errors = {
        name: message for name, message in JOIN_FORM_ERRORS.items() if not values[name]
    }
    if len(values["first_name"]) > NAME_LIMIT:
        errors["first_name"] = too_long_message(NAME_LIMIT)
    # The dropdown only offers these, but a form can be sent without the page.
    if values["cohort"] not in COHORTS:
        errors["cohort"] = JOIN_FORM_ERRORS["cohort"]
    if errors:
        return render_home(open_id=hangout_id, values=values, errors=errors), 400

    result = join_hangout(current_app.config["DATABASE"], hangout_id, **values)
    if result == "joined":
        remember_join(hangout_id)
        return redirect(url_for("pages.home", joined=hangout_id))
    if result == "duplicate":
        errors["form"] = "Someone with this first name and cohort already joined."
    elif result == "full":
        errors["form"] = "Sorry, this hangout just filled up."
    else:
        return render_home(notice="Sorry, that hangout isn't open to join."), 404
    # 409 means the request was fine but clashes with what's already saved.
    return render_home(open_id=hangout_id, values=values, errors=errors), 409


@pages.get("/hangouts/<int:hangout_id>/reminder.ics")
def reminder(hangout_id):
    """Download a calendar file with an alert one hour before the hangout."""
    hangout = find_upcoming(hangout_id)
    if hangout is None:
        abort(404)
    return Response(
        build_calendar_file(hangout),
        mimetype="text/calendar",
        headers={"Content-Disposition": 'attachment; filename="open-seat-reminder.ics"'},
    )


def get_joined_ids():
    """Return the ids of the hangouts this browser has joined."""
    return session.get("joined_ids", [])


def remember_join(hangout_id):
    """Save a hangout id in this browser's session cookie. Never save names."""
    session.permanent = True  # Lasts 31 days after the last visit.
    # Forget hangouts that are over, so the cookie stays small.
    still_upcoming = [id for id in get_joined_ids() if find_upcoming(id)]
    session["joined_ids"] = [*still_upcoming, hangout_id]


def find_upcoming(hangout_id):
    """Return the upcoming hangout with this id, or None."""
    for hangout in get_upcoming_hangouts(current_app.config["DATABASE"]):
        if hangout["id"] == hangout_id:
            return hangout
    return None


def render_home(
    open_id=None,
    just_joined=False,
    values=None,
    errors=None,
    notice=None,
    category=None,
):
    """Build the homepage.

    open_id is the hangout whose details start open. category limits the
    "Upcoming hangouts" list, but never "My hangouts".
    """
    hangouts = get_upcoming_hangouts(current_app.config["DATABASE"])
    joined_ids = get_joined_ids()
    other_hangouts = [h for h in hangouts if h["id"] not in joined_ids]
    if category:
        other_hangouts = [h for h in other_hangouts if h["category"] == category]
    return render_template(
        "index.html",
        hangouts=hangouts,
        my_hangouts=[h for h in hangouts if h["id"] in joined_ids],
        other_hangouts=other_hangouts,
        categories=CATEGORIES,
        chosen_category=category,
        joined_ids=joined_ids,
        cohorts=COHORTS,
        name_limit=NAME_LIMIT,
        open_id=open_id,
        just_joined=just_joined,
        values=values or {},
        errors=errors or {},
        notice=notice,
    )


def build_calendar_file(hangout):
    """Return the hangout as iCalendar text, which calendar apps can open."""
    details = f"Host: {hangout['host']}\n{hangout['what_to_expect']}"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Open Seat//EN",
        "BEGIN:VEVENT",
        f"UID:hangout-{hangout['id']}@open-seat",
        f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
        f"DTSTART:{hangout['starts_at']:%Y%m%dT%H%M%S}",
        f"SUMMARY:{escape_calendar_text(hangout['title'])}",
        f"LOCATION:{escape_calendar_text(hangout['place'])}",
        f"DESCRIPTION:{escape_calendar_text(details)}",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{escape_calendar_text(hangout['title'])}",
        "TRIGGER:-PT1H",  # One hour before the start.
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    # The calendar format requires \r\n at the end of every line.
    return "\r\n".join(lines) + "\r\n"


def escape_calendar_text(text):
    """Mark characters that have a special meaning in calendar files."""
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    # splitlines handles every kind of line break a browser might send.
    return "\\n".join(text.splitlines())


@pages.get("/host")
def show_host_form():
    """Show an empty form for hosting a hangout."""
    return render_host_form(values={})


@pages.post("/host")
def host_hangout():
    """Save the hangout, or show the form again with error messages."""
    values = read_host_form()
    starts_at = parse_future_time(values["starts_at"])
    max_spots = parse_spots(values["max_spots"])

    # None or blank means there was a problem with that field.
    checked = {name: values[name] for name in HOST_FORM_ERRORS}
    checked.update(starts_at=starts_at, max_spots=max_spots)
    if values["category"] not in CATEGORIES:
        checked["category"] = None
    errors = {
        name: message
        for name, message in HOST_FORM_ERRORS.items()
        if not checked[name]
    }
    limits = {
        "title": TITLE_LIMIT,
        "place": PLACE_LIMIT,
        "host": NAME_LIMIT,
        "what_to_expect": WHAT_TO_EXPECT_LIMIT,
    }
    for name, limit in limits.items():
        if len(values[name]) > limit:
            errors[name] = too_long_message(limit)
    if errors:
        # 400 tells the browser that the submitted form had a problem.
        return render_host_form(values, errors), 400

    add_hangout(current_app.config["DATABASE"], **checked)
    # Redirecting means refreshing the page won't submit the form twice.
    return redirect(url_for("pages.home"))


@pages.post("/host/suggest")
def suggest():
    """Fill in the title and "What to expect" with AI. This never saves a hangout."""
    values = read_host_form()
    idea = values["idea"]
    if not idea:
        return render_host_form(values, idea_error="Please add your idea first."), 400
    if len(idea) > IDEA_LIMIT:
        message = f"Keep your idea to {IDEA_LIMIT} characters or fewer."
        return render_host_form(values, idea_error=message), 400

    try:
        # Send only the idea. Names and the other fields never go to the AI.
        suggestion = suggest_hangout(
            idea,
            current_app.config["GEMINI_API_KEY"],
            title_limit=TITLE_LIMIT,
            what_to_expect_limit=WHAT_TO_EXPECT_LIMIT,
        )
    except SuggestionError:
        message = (
            "Couldn't get ideas right now. You can still fill in the form yourself."
        )
        # 502 means another service we rely on failed.
        return render_host_form(values, idea_error=message), 502

    # The suggestion replaces these two fields. The rest stay as typed.
    return render_host_form({**values, **suggestion}, suggested=True)


def too_long_message(limit):
    """Return the message shown when text is over its limit."""
    return f"Keep this to {limit} characters or fewer."


def read_host_form():
    """Return what the person typed in each box, tidied up."""
    values = {}
    for name in ("idea", *HOST_FORM_ERRORS):
        # Browsers count a line break as 1 character but send it as 2 (\r\n).
        text = request.form.get(name, "").replace("\r\n", "\n")
        values[name] = text.strip()  # So "   " counts as blank.
    return values


def render_host_form(values, errors=None, idea_error=None, suggested=False):
    """Build the host form page, filled with what the person typed."""
    return render_template(
        "host.html",
        values=values,
        errors=errors or {},
        idea_error=idea_error,
        suggested=suggested,
        categories=CATEGORIES,
        max_spots_limit=MAX_SPOTS_LIMIT,
        idea_limit=IDEA_LIMIT,
        title_limit=TITLE_LIMIT,
        place_limit=PLACE_LIMIT,
        name_limit=NAME_LIMIT,
        what_to_expect_limit=WHAT_TO_EXPECT_LIMIT,
    )


def parse_future_time(text):
    """Turn form text like 2027-01-05T18:00 into a datetime.

    Returns None if it isn't a real date and time, or isn't in the future.
    """
    try:
        moment = datetime.strptime(text, "%Y-%m-%dT%H:%M")
    except ValueError:
        return None
    return moment if moment > datetime.now() else None


def parse_spots(text):
    """Turn form text into a whole number of spots, or None if not allowed."""
    try:
        spots = int(text)
    except ValueError:
        return None
    return spots if 1 <= spots <= MAX_SPOTS_LIMIT else None
