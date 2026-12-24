from app.controllers import DashboardController
from app.routes.base_routes import POST, BaseRoutes


class DashboardRoutes(BaseRoutes):
    """The dashboard page and the figures it asks for."""

    NAME = "dashboard"
    CONTROLLER = DashboardController

    def _register(self, controller):
        self._private("/dashboard", "index", controller.index)
        self._private("/api/dashboard", "data", controller.data)
        self._private("/api/tips/<code>/toggle", "toggle_tip", controller.toggle_tip, POST)
