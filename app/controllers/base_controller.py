import hmac
import secrets

from flask import current_app, flash, g, redirect, request, session, url_for

from app.models.user_session import UserSession


class BaseController:
    """Parent of the controllers that need to know who is signed in:
    login check, CSRF check, session start / end and money format."""

    def __init__(self):
        self.__sessions = UserSession()   # private: children use the methods below

    # ---------------------------------------------------------- who is signed in
    def current_user(self):
        """The signed-in user (id, name, email, role) or None. Looked up once per request."""
        if "current_user" not in g:
            g.current_user = None
            g.db_error = False
            try:
                g.current_user = self.__sessions.find_user(session.get("token"))
            except Exception:                       # MySQL problem: do not guess, do not show a stack trace
                current_app.logger.exception("Could not check the login session")
                g.db_error = True
        return g.current_user

    def database_is_down(self):
        """True when the session check failed because MySQL could not be reached."""
        self.current_user()
        return g.db_error

    def require_login(self):
        """Call first in a private page. Returns a response when the person must stop
        (not signed in), or None when the page may continue:
            denied = self.require_login()
            if denied:
                return denied"""
        if self.current_user() is None and self.database_is_down():
            return "The service is unavailable right now. Please try again in a moment.", 503
        if self.current_user() is None:
            flash("Please log in to continue.", "info")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return None

    # ---------------------------------------------------------- session start / end
    def start_session(self, user_id):
        """Call after the password is verified: remember the login in the database and in the browser."""
        session.clear()
        session["token"] = self.__sessions.create(user_id)
        session["csrf"] = secrets.token_hex(16)     # proves that a form really came from our own page

    def end_session(self):
        """Forget this login everywhere: delete the database row, then empty the browser session."""
        token = session.get("token")
        if token:
            self.__sessions.destroy(token)
        session.clear()

    def end_all_sessions(self, user_id):
        """Log the user out on every device, then empty this browser's session."""
        self.__sessions.destroy_all(user_id)
        session.clear()

    # ---------------------------------------------------------- CSRF and templates
    def csrf_is_valid(self):
        expected = session.get("csrf", "")
        sent = request.form.get("csrf_token", "")
        return bool(expected) and hmac.compare_digest(expected.encode(), sent.encode())

    def template_context(self):
        """Values every template can use: {{ current_user }} and {{ form_token }}."""
        return {"current_user": self.current_user(), "form_token": session.get("csrf", "")}

    @staticmethod
    def safe_next(target, default):
        """Only allow going back to a page of this site."""
        if target and target.startswith("/") and not target.startswith("//"):
            return target
        return default

    # ---------------------------------------------------------- money format
    @staticmethod
    def money_short(value):
        """850000 -> $850k, 1250000 -> $1.3M, None -> N/A"""
        if value is None:
            return "N/A"
        value = float(value)
        for limit, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "k")):
            if abs(value) >= limit:
                scaled = int(abs(value) / limit * 10 + 0.5 + 1e-9) / 10       # round half up
                if scaled >= 1000 and suffix != "B":                            # 999,999 -> $1M
                    return BaseController.money_short(limit * 1000)
                return "$" + f"{scaled:.1f}".rstrip("0").rstrip(".") + suffix
        return f"${value:,.0f}"

    @staticmethod
    def money_full(value):
        return "N/A" if value is None else f"${float(value):,.0f}"
