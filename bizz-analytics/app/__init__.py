"""Bizz Analytics Flask application factory."""

from flask import Flask, g, render_template, request

from config import Config
from app.database import db
from app.routes import register_blueprints


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if config_overrides:
        app.config.update(config_overrides)

        # Tests using a temporary DATABASE file must use SQLite.
        if (
            "DATABASE" in config_overrides
            and "DATABASE_DRIVER" not in config_overrides
        ):
            app.config["DATABASE_DRIVER"] = "sqlite"

    db.init_app(app)
    register_blueprints(app)

    @app.context_processor
    def inject_globals():
        return {"csrf_token": getattr(g, "csrf", "") or ""}

    @app.after_request
    def no_cache_for_pages(resp):
        if not request.path.startswith("/static/"):
            resp.headers["Cache-Control"] = "no-store, max-age=0"
            resp.headers["Pragma"] = "no-cache"

        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        return resp

    @app.errorhandler(404)
    def not_found(_e):
        return render_template(
            "placeholder.html",
            title="Page not found",
            active="",
            user=None,
            message="That page does not exist."
        ), 404

    @app.errorhandler(413)
    def too_large(_e):
        return {"error": "File is too large."}, 413

    return app
