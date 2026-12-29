from app.controllers import ChecklistController
from app.routes.base_routes import POST, BaseRoutes


class ChecklistRoutes(BaseRoutes):
    """The due diligence checklist of a deal."""

    NAME = "checklist"
    CONTROLLER = ChecklistController

    def _register(self, controller):
        self._private("/deals/<int:deal_id>/checklist", "show", controller.show)
        self._private("/deals/<int:deal_id>/checklist", "add", controller.add, POST)
        self._private("/deals/<int:deal_id>/checklist/<int:item_id>/tick", "tick", controller.tick, POST)
        self._private("/deals/<int:deal_id>/checklist/<int:item_id>/note", "note", controller.note, POST)
