"""
============================================================
  OOP Concept: INHERITANCE & ENCAPSULATION (Base Controller)
============================================================
  - This is the PARENT class for all controllers.
  - It provides shared helper methods every controller
    needs (like getting form data or checking login).
  - Child classes (AuthController, ProfileController, ...)
    INHERIT all these methods and can also add their own.
============================================================
"""

import hmac
import secrets
from decimal import Decimal, InvalidOperation

from flask import current_app, flash, g, redirect, request, session, url_for

from app.models.user_session import UserSession


class BaseController:
    """
    Base Controller: parent class for all controllers.

    Provides common functionality:
      - get_form_data(): safely read form inputs
      - is_logged_in(): check if user is logged in
      - get_current_user_id(): get logged-in user's ID
      - get_current_role(): get logged-in user's role
      - flash_and_redirect(): show message and redirect
      - login_required(): stop a private page when nobody is logged in
      - csrf_check(): stop a form that did not come from our own page
    """

    def __init__(self):
        """The logins are kept in the database. The private attribute is only used by the methods below."""
        self.__sessions = UserSession()

    # ---------------------------------------------------------- the helpers every controller uses
    def get_form_data(self, *fields):
        """
        Safely get multiple form fields at once.

        Usage:
            name, email = self.get_form_data('name', 'email')

        Returns stripped strings (no extra spaces).
        """
        return tuple(request.form.get(field, "").strip() for field in fields)

    def is_logged_in(self):
        """Check if a user is currently logged in (the browser session AND the database login are both valid)."""
        return self.current_user() is not None

    def get_current_user_id(self):
        """Get the logged-in user's ID from session."""
        return session.get("user_id")

    def get_current_role(self):
        """Get the logged-in user's role from session."""
        return session.get("role")

    def flash_and_redirect(self, message, category, endpoint, **values):
        """Show a flash message and redirect to a page."""
        flash(message, category)
        return redirect(url_for(endpoint, **values))

    # ---------------------------------------------------------- who is logged in
    def current_user(self):
        """The signed-in user (id, name, email, role, avatar) or None. Looked up once per request."""
        if "current_user" not in g:
            g.current_user = None
            g.db_error = False
            try:
                g.current_user = self.__sessions.find_user(session.get("token"))
            except Exception:                       # MySQL problem: do not guess, do not show a stack trace
                current_app.logger.exception("Could not check the login session")
                g.db_error = True
            if g.current_user is None and not g.db_error and "user_id" in session:
                session.clear()                     # the login was ended elsewhere (logout / logout all devices)
            if g.current_user is not None:
                session["user_id"] = g.current_user["id"]
                session["role"] = g.current_user["role"]
        return g.current_user

    def database_is_down(self):
        """True when the login check failed because MySQL could not be reached."""
        self.current_user()
        return g.db_error

    def login_required(self):
        """Call first in a private page. Returns a response when the person must stop
        (not logged in), or None when the page may continue:
            denied = self.login_required()
            if denied:
                return denied"""
        if self.database_is_down() and self.current_user() is None:
            return "The service is unavailable right now. Please try again in a moment.", 503
        if not self.is_logged_in():
            return self.flash_and_redirect("Please log in to continue.", "info", "auth.login",
                                           next=request.full_path.rstrip("?"))
        return None

    def role_required(self, *roles):
        """Call after login_required() on pages for one kind of account (for example only buyers)."""
        if self.get_current_role() not in roles:
            return self.flash_and_redirect("That page is not available for your account type.", "info",
                                           "auth.dashboard")
        return None

    # ---------------------------------------------------------- session start / end
    def start_session(self, user_id, role):
        """Call after the password is verified: remember the login in the database and in the browser."""
        session.clear()
        session["token"] = self.__sessions.create(user_id)
        session["user_id"] = user_id
        session["role"] = role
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

    def restart_session(self, user_id, role):
        """Log out every device but keep this browser logged in (used after a password change)."""
        self.end_all_sessions(user_id)
        self.start_session(user_id, role)

    # ---------------------------------------------------------- CSRF and templates
    def csrf_is_valid(self):
        expected = session.get("csrf", "")
        sent = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")   # form, or fetch()
        return bool(expected) and hmac.compare_digest(expected.encode(), sent.encode())

    def csrf_check(self, endpoint, **values):
        """Call first in a form handler: returns a redirect when the form is not from our own page."""
        if not self.csrf_is_valid():
            return self.flash_and_redirect("Security check failed. Please try again.", "error", endpoint, **values)
        return None

    def template_context(self):
        """Values every template can use: {{ current_user }} and {{ form_token }}."""
        return {"current_user": self.current_user(), "form_token": session.get("csrf", "")}

    @staticmethod
    def safe_next(target, default):
        """Only allow going back to a page of this site."""
        if target and target.startswith("/") and not target.startswith("//"):
            return target
        return default

    @staticmethod
    def to_decimal(text):
        """'1,500' -> Decimal('1500'); empty or wrong text -> None."""
        text = (text or "").strip().replace(",", "")
        if not text:
            return None
        try:
            number = Decimal(text)
        except InvalidOperation:
            return None
        return number if number.is_finite() and number >= 0 else None

    # ---------------------------------------------------------- money format and business text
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

    def present_business(self, row):
        """Turn a business row into the text the pages show (money format and price-vs-estimate bar)."""
        ask, est = row["asking_price"], row["estimated_value"]
        revenue, profit = row["revenue"], row["profit"]
        item = {
            "id": row["id"], "name": row["name"], "industry": row["industry"],
            "location": row["location"], "description": row["description"],
            "ask": self.money_short(ask), "revenue": self.money_short(revenue), "profit": self.money_short(profit),
            "ask_full": self.money_full(ask), "revenue_full": self.money_full(revenue),
            "profit_full": self.money_full(profit), "estimated_full": self.money_full(est),
            "margin": None, "multiple": None, "gauge": None,
        }
        if revenue and profit is not None and revenue > 0:
            item["margin"] = f"{float(profit) / float(revenue) * 100:.0f}%"
        if profit and profit > 0:
            item["multiple"] = f"{float(ask) / float(profit):.1f}x"
        if est and est > 0:
            ratio = float(ask) / float(est)
            diff = round(abs(ratio - 1) * 100)
            under = ratio <= 1
            item["gauge"] = {
                "state": "under" if under else "over",
                "width": round(min(ratio / 1.5, 1) * 100, 1),     # the marker (estimate) sits at 66.7%
                "text": "Priced at the estimate" if diff == 0 else f"{diff}% {'below' if under else 'above'} estimate",
            }
        return item
