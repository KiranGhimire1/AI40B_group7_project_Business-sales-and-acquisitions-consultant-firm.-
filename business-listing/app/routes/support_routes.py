from app.controllers import SupportController
from app.routes.base_routes import POST, BaseRoutes


class SupportRoutes(BaseRoutes):
    """Customer support."""

    NAME = "support"
    CONTROLLER = SupportController

    def _register(self, controller):
        self._private("/support", "index", controller.index)
        self._private("/support", "ask", controller.ask, POST)
        self._private("/support/<int:ticket_id>", "show", controller.show)
        self._private("/support/<int:ticket_id>/reply", "reply", controller.reply, POST)
        self._private("/support/<int:ticket_id>/close", "close", controller.close, POST)
