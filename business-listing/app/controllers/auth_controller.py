from flask import current_app, flash, g, redirect, request, session, url_for

from app.controllers.base_controller import BaseController
from app.models import ActivityLog, PasswordReset, User
from app.models.user import EmailAlreadyUsed
from app.models.services import RateLimiter
from app.models.utils.security import PasswordHasher
from app.models.utils.validators import Validator


class AuthController(BaseController):
    """Register, sign in and sign out."""

    FIFTEEN_MINUTES = 15 * 60

    def __init__(self):
        self.__account_limiter = RateLimiter(5, self.FIFTEEN_MINUTES)   # one account, one address
        self.__address_limiter = RateLimiter(30, self.FIFTEEN_MINUTES)  # many accounts, one address
        self.__reset_limiter = RateLimiter(5, self.FIFTEEN_MINUTES)

    @staticmethod
    def _safe_next():
        target = request.values.get("next", "")
        is_local = (target.startswith("/") and not target.startswith("//") and "\\" not in target
                    and target.isprintable())
        return target if is_local else None

    def login(self):
        if g.user:
            return redirect(url_for("dashboard.index"))
        if request.method == "GET":
            return self._render("login.html", form={}, error=None, next=self._safe_next() or "")

        self._verify_csrf()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        address = self._client_ip()
        account = (address, email.lower())
        if self.__account_limiter.is_blocked(account) or self.__address_limiter.is_blocked(address):
            return self._login_failed(email, "Too many attempts. Wait 15 minutes and try again.", 429)

        user = User.find_by_email(email) if email else None
        correct = user.verify_password(password) if user else PasswordHasher.verify_nobody(password)
        if not correct:
            self.__account_limiter.record(account)
            self.__address_limiter.record(address)
            if user:
                ActivityLog.record(user.id, "login_failed", address)
            return self._login_failed(email, "Incorrect email or password.", 401)

        if not user.is_active:
            return self._login_failed(email, "This account is suspended. Contact us for help.", 403)

        self.__account_limiter.clear(account)
        session.clear()  # new session id on sign-in
        session["user_id"] = user.id
        session["login_stamp"] = user.login_stamp
        session["run"] = current_app.config["RUN_ID"]  # everybody signs in again after the app is restarted
        ActivityLog.record(user.id, "login", self._client_ip())
        return redirect(self._safe_next() or url_for("dashboard.index"))

    def _login_failed(self, email, message, status):
        return self._render("login.html", form={"email": email}, next=self._safe_next() or "",
                            error=message), status

    def register(self):
        if g.user:
            return redirect(url_for("dashboard.index"))
        if request.method == "GET":
            return self._render("register.html", form={"role": request.args.get("role", "buyer")},
                                errors={}, roles=User.ROLES)

        self._verify_csrf()
        form = request.form.to_dict()
        errors = Validator.registration(form)
        if not errors:
            try:
                user = User.create(form["full_name"], form["email"], form["password"], form["role"])
            except EmailAlreadyUsed:
                errors["email"] = "An account with this email already exists."
        if errors:
            form.pop("password", None)
            form.pop("confirm_password", None)
            return self._render("register.html", form=form, errors=errors, roles=User.ROLES), 400

        ActivityLog.record(user.id, "register", self._client_ip())
        flash("Account created. Sign in to continue.", "success")
        return redirect(url_for("auth.login"))

    # ---------- forgotten password ----------
    def forgot(self):
        """Answers the same for every email, so nobody can find out who has an account."""
        if request.method == "GET":
            return self._render("forgot.html", form={}, error=None, sent=False)
        self._verify_csrf()
        email = request.form.get("email", "").strip()
        if not Validator.EMAIL_PATTERN.match(email):
            return self._render("forgot.html", form={"email": email}, sent=False,
                                error="Enter a valid email address."), 400
        address = self._client_ip()
        if self.__reset_limiter.is_blocked(address):
            return self._render("forgot.html", form={"email": email}, sent=False,
                                error="Too many attempts. Wait 15 minutes and try again."), 429
        self.__reset_limiter.record(address)
        user = User.find_by_email(email)
        if user and user.is_active:
            self._deliver_reset_link(url_for("auth.reset", token=PasswordReset.create_for(user.id), _external=True))
        return self._render("forgot.html", form={}, error=None, sent=True)

    @staticmethod
    def _deliver_reset_link(link):
        """There is no email server yet, so the link is written where only the person running the app sees it."""
        if current_app.config["SESSION_COOKIE_SECURE"]:  # a public site: never put a working link in a log
            current_app.logger.error("A password reset was asked for, but no email server is set up.")
            return
        print(f"\nPassword reset link (works once, for {PasswordReset.MINUTES} minutes):\n{link}\n", flush=True)

    def reset(self, token):
        link = PasswordReset.find_valid(token)
        user = User.find_by_id(link.user_id) if link else None
        if user is None or not user.is_active:
            return self._render("reset.html", valid=False, errors={}), 404
        if request.method == "GET":
            return self._render("reset.html", valid=True, errors={})
        self._verify_csrf()
        errors = Validator.new_password(request.form)
        if errors:
            return self._render("reset.html", valid=True, errors=errors), 400
        if not link.use():
            return self._render("reset.html", valid=False, errors={}), 404
        user.change_password(request.form["password"])  # also signs out every other device
        ActivityLog.record(user.id, "password_reset", self._client_ip())
        session.pop("user_id", None)
        flash("Password changed. Sign in with the new one.", "success")
        return redirect(url_for("auth.login"))

    def logout(self):
        self._verify_csrf()
        ActivityLog.record(g.user.id, "logout", self._client_ip())
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("auth.login"))
