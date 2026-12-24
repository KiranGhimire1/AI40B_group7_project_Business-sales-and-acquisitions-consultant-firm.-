from app.controllers import ProfileController
from app.routes.base_routes import POST, BaseRoutes


class ProfileRoutes(BaseRoutes):
    """Account details, password and history."""

    NAME = "profile"
    CONTROLLER = ProfileController

    def _register(self, controller):
        self._private("/profile", "view", controller.view)
        self._private("/profile/update", "update", controller.update, POST)
        self._private("/profile/password", "password", controller.change_password, POST)
        self._private("/activity", "activity", controller.activity)
