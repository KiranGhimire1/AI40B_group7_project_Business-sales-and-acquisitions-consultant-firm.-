from app.controllers import BusinessController
from app.routes.base_routes import POST, BaseRoutes


class BusinessRoutes(BaseRoutes):
    """My Business: company details, yearly figures and revenue streams."""

    NAME = "business"
    CONTROLLER = BusinessController

    def _register(self, controller):
        self._private("/business", "index", controller.index)
        self._private("/business/save", "save", controller.save, POST)
        self._private("/business/financials", "save_year", controller.save_year, POST)
        self._private("/business/financials/<int:year>/delete", "delete_year", controller.delete_year, POST)
        self._private("/business/streams", "add_stream", controller.add_stream, POST)
        self._private("/business/streams/<int:stream_id>/delete", "delete_stream", controller.delete_stream, POST)
