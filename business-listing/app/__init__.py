"""Bizznalatics - Business Listing platform.

Python + Flask, MVC, OOP, plain MySQL 8.0 (no ORM).
models/       (M) business rules and MySQL access       controllers/  (C) what each page does
templates/    (V) the pages                             routes/       which address leads to which controller
Run:  python run.py      ->  http://127.0.0.1:5000
"""
import hmac
import mimetypes
import os
import secrets

import mysql.connector
from flask import Flask, g, render_template, request, session, url_for

from app.controllers.base_controller import BaseController
from app.models.database import Database
from app.models import Meeting, MessageThread, Notification, User
from app.models.utils.formatting import Money

mimetypes.add_type("image/webp", ".webp")  # some Windows computers do not know this type


class Application:
    """Builds and configures the Flask app (MVC: models / templates / controllers)."""

    IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")

    def __init__(self, config_class=None):
        # Loaded here, not above: the database setup also comes past this file, before .env exists.
        from app.models.services import PageTranslator
        from app.routes import register_routes
        from config import Config
        self._app = Flask(__name__)
        self._app.config.from_object(config_class or Config)
        self._app.config["RUN_ID"] = secrets.token_hex(8)  # new at every start, see load_session_user
        self._translator = PageTranslator()
        Database.initialize(self._app.config)
        register_routes(self._app)
        self._register_hooks()
        self._register_template_helpers()
        self._register_error_pages()

    @property
    def flask_app(self):
        return self._app

    # ---------- setup ----------
    def _register_hooks(self):
        app = self._app

        @app.before_request
        def load_session_user():
            if request.endpoint == "static":
                return
            if "csrf" not in session:
                session["csrf"] = secrets.token_hex(16)
            g.user = None
            if session.get("run") != app.config["RUN_ID"]:  # signed in before the app was started again
                session.pop("user_id", None)
            user_id = session.get("user_id")
            if user_id:
                g.user = User.find_by_id(user_id)
                # Sign out if the account was deleted or suspended, or its password was changed elsewhere.
                if g.user is None or not g.user.is_active or not hmac.compare_digest(
                        session.get("login_stamp", ""), g.user.login_stamp):
                    g.user = None
                    session.pop("user_id", None)

        @app.url_defaults
        def add_version(endpoint, values):
            """Puts the time of the last change in the address of our own files (?v=...), so browsers
            can keep them and still notice when one changes."""
            if endpoint == "static" and "filename" in values:
                path = os.path.join(app.static_folder, values["filename"])
                if os.path.isfile(path):
                    values["v"] = int(os.path.getmtime(path))

        @app.after_request
        def add_security_headers(resp):
            if resp.mimetype == "text/html" and not resp.is_streamed and self._speaks_nepali():
                resp.set_data(self._translator.page(resp.get_data(as_text=True)))
            if request.endpoint != "static":
                # Back button after sign-out must not show a cached private page.
                resp.headers["Cache-Control"] = "no-store, max-age=0"
                resp.headers["Pragma"] = "no-cache"
            elif resp.status_code in (200, 304):
                a_year, an_hour = 31536000, 3600
                resp.headers["Cache-Control"] = f"public, max-age={a_year if 'v' in request.args else an_hour}"
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["X-Frame-Options"] = "DENY"
            resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            microphone = "(self)" if request.endpoint == "overview.index" else "()"  # only Home listens
            resp.headers["Permissions-Policy"] = f"camera=(), microphone={microphone}, geolocation=()"
            resp.headers["Content-Security-Policy"] = self._content_policy()
            return resp

    @staticmethod
    def _speaks_nepali():
        """The landing page has Nepali of its own (static/JS/landing/i18n.js)."""
        return BaseController.preferences()["lang"] == "ne" and request.endpoint != "home.index"

    @staticmethod
    def _script_nonce():
        """A new random value for each request. Inline scripts only run if they carry it."""
        if "script_nonce" not in g:
            g.script_nonce = secrets.token_urlsafe(16)
        return g.script_nonce

    def _content_policy(self):
        """Tells the browser where code, styles and pictures may come from. If someone manages
        to put a <script> into a page, the browser refuses to run it."""
        return "; ".join((
            "default-src 'self'",
            f"script-src 'self' 'nonce-{self._script_nonce()}'",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
            "font-src 'self' https://fonts.gstatic.com",
            "img-src 'self' data:",
            "object-src 'none'",
            "base-uri 'none'",
            "form-action 'self'",
            "frame-ancestors 'none'",
        ))

    def _register_template_helpers(self):
        app = self._app
        static_img = os.path.join(app.static_folder, "images")

        def image_url(name):
            """Use your own photo (static/images/<name>.jpg/.png/.webp) if present, else the bundled SVG."""
            for ext in self.IMAGE_EXTENSIONS:
                if os.path.exists(os.path.join(static_img, name + ext)):
                    return url_for("static", filename=f"images/{name}{ext}")
            return url_for("static", filename=f"images/{name}.svg")

        def unread(model):
            """Counted when a page is drawn. A page about a database problem still has to open."""
            user = getattr(g, "user", None)
            if user is None:
                return 0
            try:
                return model.unread_count(user.id)
            except mysql.connector.Error:
                return 0

        def send_reminders():
            """There is no program that runs in the background, so a page that opens sends what is due."""
            user = getattr(g, "user", None)
            if user is None:
                return
            try:
                for meeting in Meeting.due_reminders(user.id):
                    Notification.send(user.id, "meeting", "A meeting starts soon",
                                      url_for("calendar.show", meeting_id=meeting.id),
                                      f"{meeting.title}, {meeting.start_at:%d %b %Y %H:%M}")
            except mysql.connector.Error:
                return

        @app.context_processor
        def inject_template_globals():
            send_reminders()
            return {
                "unread_messages": unread(MessageThread),
                "unread_notifications": unread(Notification),
                "csrf_token": session.get("csrf", ""),
                "current_user": getattr(g, "user", None),
                "image_url": image_url,
                "script_nonce": self._script_nonce(),
                **BaseController.preferences(),
            }

        app.add_template_filter(Money.short, "money")
        app.add_template_filter(Money.full, "money_full")

    def _register_error_pages(self):
        app = self._app

        @app.errorhandler(400)
        def bad_request(err):
            return render_template("error.html", code=400, title="Request not accepted",
                                   message=getattr(err, "description", "Bad request.")), 400

        @app.errorhandler(403)
        def forbidden(_err):
            return render_template("error.html", code=403, title="Not allowed",
                                   message="You do not have permission to do that."), 403

        @app.errorhandler(404)
        def not_found(_err):
            return render_template("error.html", code=404, title="Page not found",
                                   message="That page does not exist."), 404

        @app.errorhandler(413)
        def too_large(_err):
            return render_template("error.html", code=413, title="Too much data",
                                   message="That form is larger than the app accepts."), 413

        @app.errorhandler(500)
        def unexpected(_err):
            return render_template("error.html", code=500, title="Something went wrong",
                                   message="That did not work. Please go back and try again."), 500

        @app.errorhandler(mysql.connector.Error)
        def database_down(_err):
            return render_template(
                "error.html", code=500, title="Database problem",
                message="Could not talk to MySQL. Check that the server is running, that you ran "
                        "sql/schema.sql and seed.sql in MySQL Workbench, and that "
                        "DB_PASSWORD in .env is correct."), 500


def create_app(config_class=None):
    return Application(config_class).flask_app
