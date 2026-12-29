from app.controllers import CalendarController
from app.routes.base_routes import POST, BaseRoutes


class CalendarRoutes(BaseRoutes):
    """The calendar and its meetings."""

    NAME = "calendar"
    CONTROLLER = CalendarController

    def _register(self, controller):
        self._private("/calendar", "index", controller.index)
        self._private("/meetings/new", "new", controller.new)
        self._private("/meetings/new", "create", controller.create, POST)
        self._private("/meetings/<int:meeting_id>", "show", controller.show)
        self._private("/meetings/<int:meeting_id>/answer", "answer", controller.answer, POST)
        self._private("/meetings/<int:meeting_id>/move", "move", controller.move, POST)
        self._private("/meetings/<int:meeting_id>/cancel", "cancel", controller.cancel, POST)
