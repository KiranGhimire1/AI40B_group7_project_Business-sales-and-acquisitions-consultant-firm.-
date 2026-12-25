from app.controllers import HomeController
from app.routes.base_routes import POST, BaseRoutes


class HomeRoutes(BaseRoutes):
    """Public pages."""

    NAME = "home"
    CONTROLLER = HomeController

    def _register(self, controller):
        self._public("/", "index", controller.index)
        self._public("/about", "about", controller.about)
        self._public("/contact", "contact", controller.contact, POST)
