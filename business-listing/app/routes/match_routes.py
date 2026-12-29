from app.controllers import MatchController
from app.routes.base_routes import POST, BaseRoutes


class MatchRoutes(BaseRoutes):
    """Buyer matching."""

    NAME = "match"
    CONTROLLER = MatchController

    def _register(self, controller):
        self._private("/matches", "index", controller.index)
        self._private("/matches", "save", controller.save, POST)
