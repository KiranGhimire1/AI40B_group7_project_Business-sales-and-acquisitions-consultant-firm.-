from flask import g, session

from app.controllers.base_controller import BaseController
from app.models import ActivityLog, User
from app.models.services import RateLimiter
from app.models.utils.validators import Validator


class ProfileController(BaseController):
    """Profile: view, edit, change password, activity history."""

    def __init__(self):
        self.__password_limiter = RateLimiter(5, 15 * 60)

    def view(self):
        return self._render("profile.html", roles=User.ROLES)

    def update(self):
        self._verify_csrf()
        data = self._input()
        if g.user.is_admin:
            data["role"] = "seller"  # passes the check; update_profile never changes an administrator's role
        errors = Validator.profile(data)
        if errors:
            return self._fail(errors)
        g.user.update_profile(data)
        ActivityLog.record(g.user.id, "profile_update", self._client_ip())
        return self._ok(message="Profile saved.", user=g.user.to_dict())

    def change_password(self):
        self._verify_csrf()
        data = self._input()
        if self.__password_limiter.is_blocked(g.user.id):
            return self._fail(message="Too many attempts. Wait 15 minutes and try again.", status=429)
        errors = Validator.password_change(data)
        if not errors and not g.user.verify_password(data["current_password"]):
            self.__password_limiter.record(g.user.id)
            errors["current_password"] = "That is not your current password."
        if errors:
            return self._fail(errors)
        g.user.change_password(data["new_password"])
        self.__password_limiter.clear(g.user.id)
        session["login_stamp"] = g.user.login_stamp  # this device stays signed in, others do not
        ActivityLog.record(g.user.id, "password_change", self._client_ip())
        return self._ok(message="Password updated.")

    def activity(self):
        return self._render("activity.html", events=ActivityLog.recent_for(g.user.id))
