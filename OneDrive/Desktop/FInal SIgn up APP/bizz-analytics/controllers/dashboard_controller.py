from flask import g, redirect, url_for

from controllers.base_controller import BaseController
from models import ActivityLog


class DashboardController(BaseController):
    """Landing page after sign-in."""

    NAME = "dashboard"

    def _register_routes(self):
        self._route("/", "root", self.root)
        self._route("/dashboard", "index", self._login_required(self.index))

    def root(self):
        return redirect(url_for("dashboard.index" if g.user else "auth.login"))

    def index(self):
        stats = {
            "completeness": g.user.completeness,
            "logins": ActivityLog.login_count(g.user.id),
            "previous_login": ActivityLog.last_login_before_now(g.user.id),
        }
        return self._render("dashboard.html", stats=stats)
