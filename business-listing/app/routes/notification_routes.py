from app.controllers import NotificationController
from app.routes.base_routes import POST, BaseRoutes


class NotificationRoutes(BaseRoutes):
    """The bell."""

    NAME = "notification"
    CONTROLLER = NotificationController

    def _register(self, controller):
        self._private("/notifications", "index", controller.index)
        self._private("/notifications/<int:notification_id>", "open", controller.open)
        self._private("/notifications/read", "read_all", controller.read_all, POST)
