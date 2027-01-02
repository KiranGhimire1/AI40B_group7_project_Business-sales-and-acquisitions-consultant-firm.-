"""Bizz Analytics - Sprint 1 (US-03 Profile Management, US-30 Logout).

The team's first version. The final app is in business-listing: python app.py

Run:  python old_app.py      ->  http://127.0.0.1:5000
"""
import secrets

import mysql.connector
from flask import Flask, g, render_template, request, session

from config import Config
from controllers import all_controllers
from database import Database
from models import Message, User


class Application:
    """Builds and configures the Flask app (MVC: models / templates / controllers)."""

    def __init__(self, config_class=Config):
        self._app = Flask(__name__)
        self._app.config.from_object(config_class)
        Database.initialize(self._app.config)
        self._register_controllers()
        self._register_hooks()
        self._register_error_pages()

    @property
    def flask_app(self):
        return self._app

    def run(self, **options):
        self._app.run(**options)

    def _register_controllers(self):
        for controller in all_controllers():
            self._app.register_blueprint(controller.blueprint)

    def _register_hooks(self):
        app = self._app

        @app.before_request
        def load_session_user():
            if request.endpoint == "static":
                return
            if "csrf" not in session:
                session["csrf"] = secrets.token_hex(16)
            g.user = None
            user_id = session.get("user_id")
            if user_id:
                g.user = User.find_by_id(user_id)
                if g.user is None:  # account was deleted
                    session.pop("user_id", None)

        @app.context_processor
        def inject_template_globals():
            user = getattr(g, "user", None)
            return {"csrf_token": session.get("csrf", ""), "current_user": user,
                    "currency": app.config["CURRENCY"],
                    "unread_messages": lambda: Message.unread_count(user.id) if user else 0}

        @app.after_request
        def add_security_headers(resp):
            if request.endpoint != "static":
                # Back button after sign-out must not show a cached private page.
                resp.headers["Cache-Control"] = "no-store, max-age=0"
                resp.headers["Pragma"] = "no-cache"
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["X-Frame-Options"] = "DENY"
            return resp

    def _register_error_pages(self):
        app = self._app

        @app.errorhandler(400)
        def bad_request(err):
            return render_template("error.html", code=400, title="Request not accepted",
                                   message=getattr(err, "description", "Bad request.")), 400

        @app.errorhandler(404)
        def not_found(_err):
            return render_template("error.html", code=404, title="Page not found",
                                   message="That page does not exist."), 404

        @app.errorhandler(mysql.connector.Error)
        def database_down(_err):
            return render_template(
                "error.html", code=500, title="Database problem",
                message="Could not talk to MySQL. Check that the server is running and that "
                        "DB_USER / DB_PASSWORD in config.py are correct."), 500


def create_app():
    return Application().flask_app


if __name__ == "__main__":
    Application().run(debug=True)
