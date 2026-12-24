from app.controllers import RecordsController
from app.routes.base_routes import POST, BaseRoutes


class RecordsRoutes(BaseRoutes):
    """Sales & Stock: the page and one address for each form."""

    NAME = "records"
    CONTROLLER = RecordsController

    def _register(self, controller):
        self._private("/records", "index", controller.index)
        for name in controller.FORMS:
            self._private(f"/records/{name}", name, controller.adding(name), POST)
