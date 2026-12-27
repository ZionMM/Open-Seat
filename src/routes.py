"""Routes: the Flask endpoints."""

from datetime import datetime

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from src.data_layer import add_hangout, get_upcoming_hangouts

# A blueprint is a group of routes that main.py connects to the app.
pages = Blueprint("pages", __name__)

MAX_SPOTS_LIMIT = 100

# Each field on the host form, and the message shown when it has a problem.
HOST_FORM_ERRORS = {
    "title": "Please add a title.",
    "starts_at": "Pick a date and time in the future.",
    "place": "Please add a place.",
    "max_spots": f"Enter a whole number from 1 to {MAX_SPOTS_LIMIT}.",
    "host": "Please add your first name.",
    "what_to_expect": "Please say what to expect.",
}


@pages.app_template_filter("friendly_time")
def friendly_time(moment):
    """Turn a datetime into text like "Tue, Jan 5 at 6:00 PM" for templates."""
    hour = moment.hour % 12 or 12  # 0 and 12 both show as 12.
    return f"{moment:%a, %b} {moment.day} at {hour}:{moment:%M %p}"


@pages.get("/")
def home():
    """Show the homepage with upcoming hangouts."""
    hangouts = get_upcoming_hangouts(current_app.config["DATABASE"])
    return render_template("index.html", hangouts=hangouts)


@pages.get("/host")
def show_host_form():
    """Show an empty form for hosting a hangout."""
    return render_host_form(values={}, errors={})


@pages.post("/host")
def host_hangout():
    """Save the hangout, or show the form again with error messages."""
    # strip() removes spaces at the ends, so "   " counts as blank.
    values = {name: request.form.get(name, "").strip() for name in HOST_FORM_ERRORS}
    starts_at = parse_future_time(values["starts_at"])
    max_spots = parse_spots(values["max_spots"])

    # None or blank means there was a problem with that field.
    checked = {**values, "starts_at": starts_at, "max_spots": max_spots}
    errors = {
        name: message
        for name, message in HOST_FORM_ERRORS.items()
        if not checked[name]
    }
    if errors:
        # 400 tells the browser that the submitted form had a problem.
        return render_host_form(values, errors), 400

    add_hangout(current_app.config["DATABASE"], **checked)
    # Redirecting means refreshing the page won't submit the form twice.
    return redirect(url_for("pages.home"))


def render_host_form(values, errors):
    """Build the host form page, filled with what the person typed."""
    return render_template(
        "host.html", values=values, errors=errors, max_spots_limit=MAX_SPOTS_LIMIT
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
