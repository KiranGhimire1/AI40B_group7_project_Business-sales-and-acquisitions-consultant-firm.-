from app.controllers import PreferenceController
from app.routes.base_routes import POST, BaseRoutes


class PreferenceRoutes(BaseRoutes):
    """Dark or light, English or Nepali."""

    NAME = "preference"
    CONTROLLER = PreferenceController

    def _register(self, controller):
        self._public("/preferences", "save", controller.save, POST)
