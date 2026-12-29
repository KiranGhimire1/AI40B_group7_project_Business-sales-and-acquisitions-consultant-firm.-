from app.controllers import ConsultantController
from app.routes.base_routes import POST, BaseRoutes


class ConsultantRoutes(BaseRoutes):
    """Consultants and their reviews."""

    NAME = "consultant"
    CONTROLLER = ConsultantController

    def _register(self, controller):
        self._public("/consultants", "index", controller.index)
        self._public("/consultants/<int:consultant_id>", "show", controller.show)
        self._private("/consultants/me", "edit", controller.edit)
        self._private("/consultants/me", "save", controller.save, POST)
        self._private("/consultants/<int:consultant_id>/review", "review", controller.review, POST)
        self._private("/consultants/<int:consultant_id>/review/delete", "delete_review", controller.delete_review, POST)
        self._private("/reviews/<int:review_id>/report", "report", controller.report, POST)
