"""Login / register (minimal, so Profile + Logout can be tested end to end) and
US-30 Logout.

NOTE FOR THE TEAM: US-01 (Registration & Login) and US-02 (Reset Password) are owned
by Saugat and Sunraj. The /login and /register below are a small stand-in so this
module runs on its own. Replace them with the real ones when merging; the only thing
Profile + Logout need from them is `create_session(user_id)` and the cookie.
"""
from flask import (Blueprint, current_app, g, jsonify, make_response, redirect,
                   render_template, request, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from app.database.db import execute, now_iso, query_one
from app.services.auth_service import create_session, destroy_all_sessions, destroy_session
from app.utils.decorators import login_required, load_user
from app.utils.validators import clean_email, clean_name, password_error

bp = Blueprint("auth", __name__)

MESSAGES = {
    "logged_out": ("success", "You have been logged out successfully."),
    "logged_out_all": ("success", "You have been logged out of all devices."),
    "login_required": ("info", "Please log in to continue."),
    "registered": ("success", "Account created. You can log in now."),
}


def _safe_next(target):
    """Only allow same-site relative redirects."""
    if (
        isinstance(target, str)
        and target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
    ):
        return target
    return url_for("profile.profile_page")


def _set_session_cookie(resp, token, expires):
    resp.set_cookie(
        current_app.config["AUTH_COOKIE_NAME"], token,
        expires=expires, httponly=True, samesite="Lax",
        secure=current_app.config["COOKIE_SECURE"], path="/",
    )


def _clear_session_cookie(resp):
    resp.delete_cookie(current_app.config["AUTH_COOKIE_NAME"], path="/")


@bp.route("/")
def index():
    load_user()
    return redirect(url_for("profile.profile_page") if g.user else url_for("auth.login"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    load_user()
    banner = MESSAGES.get(request.args.get("msg"))
    if request.method == "GET":
        if g.user:
            return redirect(url_for("profile.profile_page"))
        return render_template("login.html", banner=banner, email="")

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    user = query_one("SELECT * FROM users WHERE email = ?", (email,))
    # Same message for unknown email and wrong password (no account enumeration).
    if not user or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Incorrect email or password.", email=email), 401

    token, expires = create_session(user["id"])
    resp = make_response(redirect(_safe_next(request.args.get("next"))))
    _set_session_cookie(resp, token, expires)
    return resp


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html", form={}, errors={})

    form = {k: (request.form.get(k) or "").strip() for k in ("name", "email", "role")}
    password = request.form.get("password") or ""
    errors = {}
    form["name"], e = clean_name(form["name"]);  e and errors.update(name=e)
    form["email"], e = clean_email(form["email"]); e and errors.update(email=e)
    if form["role"] not in ("seller", "buyer", "consultant"):
        errors["role"] = "Choose seller, buyer/investor or consultant."
    e = password_error(password);  e and errors.update(password=e)
    if "email" not in errors and query_one("SELECT id FROM users WHERE email = ?", (form["email"],)):
        errors["email"] = "An account with this email already exists."
    if errors:
        return render_template("register.html", form=form, errors=errors), 400

    ts = now_iso()
    execute(
        """INSERT INTO users (name, email, password_hash, role, email_verified, created_at, updated_at)
           VALUES (?,?,?,?,1,?,?)""",   # email_verified=1: real verification belongs to US-01
        (form["name"], form["email"], generate_password_hash(password), form["role"], ts, ts),
    )
    return redirect(url_for("auth.login", msg="registered"))


# ----------------------------------------------------------------- US-30 LOGOUT
@bp.route("/logout", methods=["POST"])
def logout():
    """One click -> invalidate token -> clear cookie -> redirect to login with a message.

    Idempotent: if the session is already gone we still end up on the login page.
    """
    load_user()
    if g.user is not None:
        # CSRF check so another website cannot log the user out silently.
        import hmac
        sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        if not hmac.compare_digest(sent, g.csrf or ""):
            return jsonify(error="Security check failed. Refresh the page and try again."), 403
        destroy_session(g.session_token)          # token invalidated server-side

    if request.accept_mimetypes.best == "application/json":
        resp = make_response(jsonify(message=MESSAGES["logged_out"][1],
                                     redirect=url_for("auth.login", msg="logged_out")))
    else:
        resp = make_response(redirect(url_for("auth.login", msg="logged_out"), 303))
    _clear_session_cookie(resp)
    return resp


@bp.route("/logout/all", methods=["POST"])
@login_required
def logout_all():
    """Extra: end this account's session on every device."""
    destroy_all_sessions(g.user["id"])
    resp = make_response(redirect(url_for("auth.login", msg="logged_out_all"), 303))
    _clear_session_cookie(resp)
    return resp
