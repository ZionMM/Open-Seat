"""Routes: the Flask endpoints."""

from flask import Blueprint, render_template

# A blueprint is a group of routes that main.py connects to the app.
pages = Blueprint("pages", __name__)


@pages.get("/")
def home():
    """Show the homepage."""
    return render_template("index.html")
