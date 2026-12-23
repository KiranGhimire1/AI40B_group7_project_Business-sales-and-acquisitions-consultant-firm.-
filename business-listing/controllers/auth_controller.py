from flask import flash, g, redirect, request, session, url_for

from controllers.base_controller import BaseController
from models import ActivityLog, User
from models.user import EmailAlreadyUsed
from services import RateLimiter
from utils.security import PasswordHasher
from utils.validators import Validator


class AuthController(BaseController):
    """Register, sign in and sign out."""

    NAME = "auth"
    FIFTEEN_MINUTES = 15 * 60

    def __init__(self):
        self.__account_limiter = RateLimiter(5, self.FIFTEEN_MINUTES)   # one account, one address
        self.__address_limiter = RateLimiter(30, self.FIFTEEN_MINUTES)  # many accounts, one address
        super().__init__()

    def _register_routes(self):
        self._route("/login", "login", self.login, ("GET", "POST"))
        self._route("/register", "register", self.register, ("GET", "POST"))
        self._route("/logout", "logout", self._login_required(self.logout), ("POST",))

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

        self.__account_limiter.clear(account)
        session.clear()  # new session id on sign-in
        session["user_id"] = user.id
        session["login_stamp"] = user.login_stamp
        session.permanent = True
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

    def logout(self):
        self._verify_csrf()
        ActivityLog.record(g.user.id, "logout", self._client_ip())
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("auth.login"))
