from flask import flash, g, redirect, request, session, url_for

from controllers.base_controller import BaseController
from models import ActivityLog, User
from models.user import EmailAlreadyUsed
from utils.validators import Validator


class AuthController(BaseController):
    """Register, sign in and sign out (US-30)."""

    NAME = "auth"

    def _register_routes(self):
        self._route("/login", "login", self.login, ("GET", "POST"))
        self._route("/register", "register", self.register, ("GET", "POST"))
        self._route("/logout", "logout", self._login_required(self.logout), ("POST",))

    def login(self):
        if g.user:
            return redirect(url_for("dashboard.index"))
        if request.method == "GET":
            return self._render("login.html", form={}, error=None)

        self._verify_csrf()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = User.find_by_email(email) if email else None
        if user is None or not user.verify_password(password):
            return self._render("login.html", form={"email": email},
                                error="Incorrect email or password."), 401

        return_to = session.get("return_to")
        session.clear()  # new session id on sign-in
        session["user_id"] = user.id
        session.permanent = True
        ActivityLog.record(user.id, "login", self._client_ip())
        if return_to:  # they arrived through a shared listing link
            return redirect(url_for("listing.detail", listing_id=return_to))
        return redirect(url_for("dashboard.index"))

    def register(self):
        if g.user:
            return redirect(url_for("dashboard.index"))
        if request.method == "GET":
            return self._render("register.html", form={}, errors={})

        self._verify_csrf()
        form = request.form.to_dict()
        errors = Validator.registration(form)
        if not errors:
            try:
                user = User.create(form["full_name"], form["email"], form["password"])
            except EmailAlreadyUsed:
                errors["email"] = "An account with this email already exists."
        if errors:
            form.pop("password", None)
            form.pop("confirm_password", None)
            return self._render("register.html", form=form, errors=errors), 400

        ActivityLog.record(user.id, "register", self._client_ip())
        flash("Account created. Sign in to continue.", "success")
        return redirect(url_for("auth.login"))

    def logout(self):
        self._verify_csrf()
        ActivityLog.record(g.user.id, "logout", self._client_ip())
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("auth.login"))
