"""Entry point: creates and starts the Flask app."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from src.data_layer import DEFAULT_DATABASE, create_tables
from src.routes import pages

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
PLACEHOLDER_KEY = "your-key-here"  # The example value in .env.example.

MISSING_KEY_MESSAGE = """SECRET_KEY is missing, so the app can't start.

To fix it:
1. If you don't have a .env file, run:  cp .env.example .env
2. Create a key:  python3 -c "import secrets; print(secrets.token_hex(32))"
3. In .env, set SECRET_KEY= to that key, with no space after the = sign."""


def get_secret_key(env_file=ENV_FILE):
    """Read SECRET_KEY from .env, or explain how to fix it if it isn't there."""
    load_dotenv(env_file)
    key = os.environ.get("SECRET_KEY", "").strip()
    if not key or key == PLACEHOLDER_KEY:
        raise RuntimeError(MISSING_KEY_MESSAGE)
    return key


def get_gemini_key():
    """Read GEMINI_API_KEY, or return None. The app works without it.

    Call this after get_secret_key(), which loads the .env file.
    """
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    return None if key in ("", PLACEHOLDER_KEY) else key


def create_app(database=DEFAULT_DATABASE, secret_key=None, gemini_api_key=None):
    """Build the Flask app and connect its pages and database.

    Tests pass in a temporary database and fake keys, so they never touch
    the real database or read .env.
    """
    if secret_key is None:
        secret_key = get_secret_key()
        gemini_api_key = get_gemini_key()

    app = Flask(__name__)
    app.config["DATABASE"] = database
    # Flask signs the session cookie with this key, so nobody can alter it.
    app.config["SECRET_KEY"] = secret_key
    app.config["GEMINI_API_KEY"] = gemini_api_key
    # Other websites can't send this cookie along with a form they submit.
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    create_tables(database)
    app.register_blueprint(pages)
    return app


if __name__ == "__main__":
    try:
        app = create_app()
    except RuntimeError as error:
        sys.exit(str(error))  # Show only the message, not a long traceback.
    # Port 5001 because macOS often uses 5000 for AirPlay.
    # debug=True reloads the app when code changes. Only for local development.
    app.run(port=5001, debug=True)
