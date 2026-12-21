"""login_required + CSRF protection."""
import hmac
from functools import wraps

from flask import current_app, flash, g, jsonify, redirect, request, url_for

from services.auth_service import get_session


def load_user():
    """Populate g.user / g.csrf from the session cookie (or None)."""
    token = request.cookies.get(current_app.config["AUTH_COOKIE_NAME"])
    found = get_session(token)
    g.session_token = token
    if found:
        g.user, g.csrf = found
    else:
        g.user, g.csrf = None, None


def _wants_json():
    return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        load_user()
        if g.user is None:
            if _wants_json():
                return jsonify(error="Your session has expired. Please log in again."), 401
            return redirect(url_for("auth.login", next=request.path, msg="login_required"))
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
            if not hmac.compare_digest(sent, g.csrf or ""):
                if _wants_json():
                    return jsonify(error="Security check failed. Refresh the page and try again."), 403
                return redirect(url_for("auth.login", msg="login_required"))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    """login_required + the signed-in user must have one of `roles` (checked on the server, never by the UI)."""
    def decorator(view):
        @wraps(view)
        def checked(*args, **kwargs):
            if g.user["role"] not in roles:
                if _wants_json():
                    return jsonify(error="You do not have access to this."), 403
                flash("You do not have access to that page.", "error")
                return redirect(url_for("dashboard.dashboard_page"))
            return view(*args, **kwargs)
        return login_required(checked)
    return decorator
