from app.controllers import DealController
from app.routes.base_routes import POST, BaseRoutes


class DealRoutes(BaseRoutes):
    """My deals."""

    NAME = "deal"
    CONTROLLER = DealController

    def _register(self, controller):
        self._private("/deals", "index", controller.index)
        self._private("/deals/<int:deal_id>", "show", controller.show)
        self._private("/deals/<int:deal_id>/offer", "change_offer", controller.change_offer, POST)
        self._private("/deals/<int:deal_id>/move", "move", controller.move, POST)
        self._private("/listings/<int:listing_id>/offer", "offer", controller.offer, POST)
