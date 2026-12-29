from app.controllers import ShareController
from app.routes.base_routes import BaseRoutes


class ShareRoutes(BaseRoutes):
    """Public pages of listings, for links that people send around."""

    NAME = "share"
    CONTROLLER = ShareController

    def _register(self, controller):
        self._public("/share/<int:listing_id>", "show", controller.show)
