from app.controllers import ReportController
from app.routes.base_routes import BaseRoutes


class ReportRoutes(BaseRoutes):
    """Reports of the person's own business."""

    NAME = "report"
    CONTROLLER = ReportController

    def _register(self, controller):
        self._private("/reports", "index", controller.index)
        self._private("/reports/download", "download", controller.download)
