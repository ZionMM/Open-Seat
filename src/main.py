"""Entry point: creates and starts the Flask app."""

from flask import Flask

from src.routes import pages


def create_app():
    """Build the Flask app and connect its pages."""
    app = Flask(__name__)
    app.register_blueprint(pages)
    return app


if __name__ == "__main__":
    # Port 5001 because macOS often uses 5000 for AirPlay.
    # debug=True reloads the app when code changes. Only for local development.
    create_app().run(port=5001, debug=True)
