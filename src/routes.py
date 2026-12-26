"""Routes: the Flask endpoints."""

from flask import Blueprint, current_app, render_template

from src.data_layer import get_upcoming_hangouts

# A blueprint is a group of routes that main.py connects to the app.
pages = Blueprint("pages", __name__)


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
