from app.controllers import OverviewController
from app.routes.base_routes import POST, BaseRoutes


class OverviewRoutes(BaseRoutes):
    """Home for a signed-in owner, with the assistant."""

    NAME = "overview"
    CONTROLLER = OverviewController

    def _register(self, controller):
        self._private("/home", "index", controller.index)
        self._private("/api/ask", "ask", controller.ask, POST)
