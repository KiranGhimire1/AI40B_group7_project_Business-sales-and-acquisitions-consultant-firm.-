"""Bizz Analytics - Sprint 1 (US-03 Profile Management, US-30 Logout).

Run:  python app.py      ->  http://127.0.0.1:5000
"""
from flask import Flask, g, render_template, request

from config import Config
from database import db
from routes import documents, register_blueprints


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    db.init_app(app)
    register_blueprints(app)
    documents.init_documents(app)          # US-12 Secure Documents
    app.register_blueprint(documents.bp)

    @app.context_processor
    def inject_globals():
        return {"csrf_token": getattr(g, "csrf", "") or ""}

    @app.after_request
    def no_cache_for_pages(resp):
        # After logout the browser's Back button must not show a cached private page.
        if not request.path.startswith("/static/"):
            resp.headers["Cache-Control"] = "no-store, max-age=0"
            resp.headers["Pragma"] = "no-cache"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        return resp

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("placeholder.html", title="Page not found", active="", user=None,
                               message="That page does not exist."), 404

    @app.errorhandler(413)
    def too_large(_e):
        return {"error": "File is too large."}, 413

    return app


if __name__ == "__main__":
    # HTTPS so documents are encrypted in transit (US-12). Use:  python app.py --http  for plain HTTP.
    import sys
    create_app().run(debug=True, ssl_context=None if "--http" in sys.argv else "adhoc")