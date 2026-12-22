
"""
============================================================
  OOP Concept: INHERITANCE & POLYMORPHISM (Auth Controller)
============================================================
  - AuthController INHERITS from BaseController.
  - It gets all helper methods (get_form_data, is_logged_in)
    from the parent FOR FREE: no need to rewrite them!
  - Each method in this class handles one authentication task.
  - register() calls every Validator the same way, whatever
    its type: this is POLYMORPHISM.
============================================================
"""

from flask import render_template, request, flash, redirect, url_for, current_app, session

from app.controllers.base_controller import BaseController
from app.models.buyer_matcher import BuyerMatcher
from app.models.business import Business
from app.models.user import User
from app.models.validator import (
    NameValidator,
    EmailValidator,
    PasswordValidator,
    ChoiceValidator,
)


class AuthController(BaseController):
    """
    Handles authentication: login, register, logout, dashboard.

    Inherits shared methods from BaseController.
    """

    ACCOUNT_TYPES = ("buyer", "seller", "consultant")

    def __init__(self):
        """Create the model objects used by this controller."""
        super().__init__()
        self.user_model = User()
        self.business_model = Business()
        self.matcher = BuyerMatcher()

    # ----------------------------------------------------------
    # Login
    # ----------------------------------------------------------

    def login(self):
        if request.method == "POST":
            email, = self.get_form_data("email")
            email = email.lower()
            password = request.form.get("password", "")

            if not email or not password:
                flash("Please enter your email and password.", "error")
                return render_template("login.html", email=email)

            user = User()

            try:
                found = user.load_by_email(email)
            except Exception:
                current_app.logger.exception("Login: database error")
                flash(
                    "The service is unavailable right now. Please try again in a moment.",
                    "error",
                )
                return render_template("login.html", email=email), 503

            if not found or not user.check_password(password):
                flash("Email or password is incorrect.", "error")
                return render_template("login.html", email=email), 401

            self.start_session(user.id, user.role)
            flash("Welcome back, " + user.name + "!", "success")

            return redirect(
                self.safe_next(
                    request.args.get("next"),
                    url_for("auth.dashboard"),
                )
            )

        if self.is_logged_in():
            return redirect(url_for("auth.dashboard"))

        return render_template("login.html")

    # ----------------------------------------------------------
    # Register
    # ----------------------------------------------------------

    def register(self):
        if request.method == "POST":
            name, email, role = self.get_form_data("name", "email", "role")
            email = email.lower()
            role = role or "buyer"

            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            form = {
                "name": name,
                "email": email,
                "role": role,
            }

            if not name or not email or not password:
                flash("Please fill in all the fields.", "error")
                return render_template("register.html", **form)

            rules = (
                (NameValidator(), name),
                (EmailValidator(), email),
                (PasswordValidator(), password),
                (
                    ChoiceValidator(
                        "an account type",
                        self.ACCOUNT_TYPES,
                        required=True,
                    ),
                    role,
                ),
            )

            for rule, value in rules:
                error = rule.check(value)

                if error:
                    flash(error, "error")
                    return render_template("register.html", **form)

            if password != confirm_password:
                flash("Passwords do not match.", "error")
                return render_template("register.html", **form)

            user = User(name, email, password, role)

            try:
                if user.email_exists():
                    flash(
                        "An account with this email already exists.",
                        "error",
                    )
                    return render_template("register.html", **form)

                user.save()

            except Exception:
                current_app.logger.exception("Register: database error")
                flash(
                    "The service is unavailable right now. Please try again in a moment.",
                    "error",
                )
                return render_template("register.html", **form), 503

            return self.flash_and_redirect(
                "Account created. You can log in now.",
                "success",
                "auth.login",
            )

        return render_template("register.html", role="buyer")

    # ----------------------------------------------------------
    # Logout
    # ----------------------------------------------------------

    def logout(self):
        """POST /logout: end this login safely. Safe to repeat."""

        # Capture these BEFORE current_user() can clear an invalid session.
        had_login_session = bool(
            session.get("token") or session.get("user_id")
        )
        csrf_valid = self.csrf_is_valid()

        # Check the database before returning a CSRF error.
        # A database outage must return 503, not 403.
        user = self.current_user()

        if user is None and self.database_is_down():
            return (
                "The service is unavailable right now. Please try again in a moment.",
                503,
            )

        # An existing login session must have a valid CSRF token.
        if had_login_session and not csrf_valid:
            return (
                "Security check failed. Go back, refresh the page and try again.",
                403,
            )

        if user is not None:
            self.end_session()

        flash("You have been logged out successfully.", "success")
        return redirect(url_for("auth.login"), 303)

    # ----------------------------------------------------------
    # Logout all devices
    # ----------------------------------------------------------

    def logout_all(self):
        """POST /logout/all: end every login of this account."""

        denied = self.login_required()

        if denied:
            return denied

        if not self.csrf_is_valid():
            return (
                "Security check failed. Go back, refresh the page and try again.",
                403,
            )

        self.end_all_sessions(self.get_current_user_id())

        flash("You have been logged out of all devices.", "success")
        return redirect(url_for("auth.login"), 303)

    # ----------------------------------------------------------
    # Dashboard
    # ----------------------------------------------------------

    def dashboard(self):
        denied = self.login_required()

        if denied:
            return denied

        try:
            summary = self.business_model.summary()
            latest = self.business_model.latest(5)

            top_matches = None
            seller_numbers = None

            if self.get_current_role() == "buyer":
                found = self.matcher.matches_for_buyer(
                    self.get_current_user_id(),
                    limit=3,
                )

                if found is not None:
                    top_matches = [
                        {
                            "id": match["business"]["id"],
                            "name": match["business"]["name"],
                            "industry": match["business"]["industry"],
                            "ask": self.money_short(
                                match["business"]["asking_price"]
                            ),
                            "score": match["score"],
                        }
                        for match in found
                    ]

            elif self.get_current_role() == "seller":
                groups = self.matcher.buyers_for_seller(
                    self.get_current_user_id()
                )

                seller_numbers = {
                    "listings": len(groups),
                    "buyers": len({
                        buyer["name"]
                        for group in groups
                        for buyer in group["buyers"]
                    }),
                }

        except Exception:
            current_app.logger.exception("Dashboard: database error")

            return render_template(
                "dashboard.html",
                db_error=True,
                summary=None,
                latest=[],
            ), 503

        cards = {
            "total": summary["total"],
            "total_ask": self.money_short(summary["total_ask"]),
            "average_ask": self.money_short(summary["average_ask"]),
        }

        latest = [
            {
                "id": row["id"],
                "name": row["name"],
                "industry": row["industry"],
                "location": row["location"],
                "ask": self.money_short(row["asking_price"]),
            }
            for row in latest
        ]

        return render_template(
            "dashboard.html",
            db_error=False,
            summary=cards,
            latest=latest,
            top_matches=top_matches,
            seller_numbers=seller_numbers,
        )
