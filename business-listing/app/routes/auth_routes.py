from app.controllers import AuthController
from app.routes.base_routes import GET_AND_POST, POST, BaseRoutes


class AuthRoutes(BaseRoutes):
    """Register, sign in, forgotten passwords and sign out."""

    NAME = "auth"
    CONTROLLER = AuthController

    def _register(self, controller):
        self._public("/login", "login", controller.login, GET_AND_POST)
        self._public("/register", "register", controller.register, GET_AND_POST)
        self._public("/forgot-password", "forgot", controller.forgot, GET_AND_POST)
        self._public("/reset-password/<token>", "reset", controller.reset, GET_AND_POST)
        self._private("/logout", "logout", controller.logout, POST)
