from flask import g, jsonify, request

from controllers.base_controller import BaseController
from models import ActivityLog
from utils.validators import Validator


class ProfileController(BaseController):
    """Profile management (US-03): view, edit, change password, activity history."""

    NAME = "profile"

    def _register_routes(self):
        self._route("/profile", "view", self._login_required(self.view))
        self._route("/profile/update", "update", self._login_required(self.update), ("POST",))
        self._route("/profile/password", "password", self._login_required(self.change_password), ("POST",))
        self._route("/activity", "activity", self._login_required(self.activity))

    def view(self):
        return self._render("profile.html")

    def update(self):
        self._verify_csrf()
        data = request.get_json(silent=True) or request.form.to_dict()
        errors = Validator.profile(data)
        if errors:
            return jsonify(ok=False, errors=errors), 400
        g.user.update_profile(data)
        ActivityLog.record(g.user.id, "profile_update", self._client_ip())
        return jsonify(ok=True, message="Profile saved.", user=g.user.to_dict())

    def change_password(self):
        self._verify_csrf()
        data = request.get_json(silent=True) or request.form.to_dict()
        errors = Validator.password_change(data)
        if not errors and not g.user.verify_password(data["current_password"]):
            errors["current_password"] = "That is not your current password."
        if errors:
            return jsonify(ok=False, errors=errors), 400
        g.user.change_password(data["new_password"])
        ActivityLog.record(g.user.id, "password_change", self._client_ip())
        return jsonify(ok=True, message="Password updated.")

    def activity(self):
        return self._render("activity.html", events=ActivityLog.recent_for(g.user.id))
