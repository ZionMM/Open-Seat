"""Entry point: creates and starts the Flask app."""

from flask import Flask

from src.data_layer import DEFAULT_DATABASE, create_tables
from src.routes import pages


def create_app(database=DEFAULT_DATABASE):
    """Build the Flask app and connect its pages and database.

    Tests pass in a temporary database so they never touch the real one.
    """
    app = Flask(__name__)
    app.config["DATABASE"] = database
    create_tables(database)
    app.register_blueprint(pages)
    return app


if __name__ == "__main__":
    # Port 5001 because macOS often uses 5000 for AirPlay.
    # debug=True reloads the app when code changes. Only for local development.
    create_app().run(port=5001, debug=True)
