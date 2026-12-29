from flask import abort, g, redirect, url_for

from app.controllers.base_controller import BaseController
from app.models import Notification


class NotificationController(BaseController):
    """The list behind the bell."""

    def index(self):
        return self._render("notifications.html", items=Notification.for_user(g.user.id))

    def open(self, notification_id):
        found = Notification.open(notification_id, g.user.id)
        if found is None:
            abort(404)
        return redirect(found.link)

    def read_all(self):
        self._verify_csrf()
        Notification.mark_all_read(g.user.id)
        return redirect(url_for("notification.index"))
