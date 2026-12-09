from flask import render_template, request, flash, redirect, url_for, current_app

from app.controllers.base_controller import BaseController
from app.models.user import User
from app.models.validator import NameValidator, EmailValidator, PasswordValidator

class AuthController(BaseController):
    def __init__(self):
        super().__init__()

    def login(self):
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not email or not password:
                flash("Please enter your email and password.", "error")
                return render_template("login.html", email=email)

            user = User()
            try:
                found = user.load_by_email(email)
            except Exception:
                current_app.logger.exception("Login: database error")
                flash("The service is unavailable right now. Please try again in a moment.", "error")
                return render_template("login.html", email=email), 503

            if not found or not user.check_password(password):
                flash("Email or password is incorrect.", "error")
                return render_template("login.html", email=email), 401

            self.start_session(user.id)
            flash("Welcome back, " + user.name + "!", "success")
            return redirect(self.safe_next(request.args.get("next"), url_for("account.dashboard")))

        if self.current_user() is not None:
            return redirect(url_for("account.dashboard"))
        return render_template("login.html")

    def register(self):
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not name or not email or not password:
                flash("Please fill in all the fields.", "error")
                return render_template("register.html", name=name, email=email)

            # Each validator is a different class, but we call all of them the same way: check()
            for rule, value in ((NameValidator(), name), (EmailValidator(), email), (PasswordValidator(), password)):
                error = rule.check(value)
                if error:
                    flash(error, "error")
                    return render_template("register.html", name=name, email=email)

            if password != confirm_password:
                flash("Passwords do not match.", "error")
                return render_template("register.html", name=name, email=email)

            user = User(name, email, password)
            try:
                if user.email_exists():
                    flash("An account with this email already exists.", "error")
                    return render_template("register.html", name=name, email=email)
                user.save()
            except Exception:
                current_app.logger.exception("Register: database error")
                flash("The service is unavailable right now. Please try again in a moment.", "error")
                return render_template("register.html", name=name, email=email), 503

            flash("Account created. You can log in now.", "success")
            return redirect(url_for("auth.login"))

        return render_template("register.html")

    def logout(self):
        """POST /logout : end this login. Safe to repeat: if the session is already gone,
        the person still lands on the login page."""
        user = self.current_user()
        if user is None and self.database_is_down():
            return "The service is unavailable right now. Please try again in a moment.", 503
        if user is not None:
            if not self.csrf_is_valid():            # another website must not log people out silently
                return "Security check failed. Go back, refresh the page and try again.", 403
            self.end_session()
        flash("You have been logged out successfully.", "success")
        return redirect(url_for("auth.login"), 303)

    def logout_all(self):
        """POST /logout/all : end every login of this account (all devices)."""
        denied = self.require_login()
        if denied:
            return denied
        if not self.csrf_is_valid():
            return "Security check failed. Go back, refresh the page and try again.", 403
        self.end_all_sessions(self.current_user()["id"])
        flash("You have been logged out of all devices.", "success")
        return redirect(url_for("auth.login"), 303)

