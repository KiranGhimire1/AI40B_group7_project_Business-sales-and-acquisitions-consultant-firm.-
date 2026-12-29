from app.controllers import MessageController
from app.routes.base_routes import POST, BaseRoutes


class MessageRoutes(BaseRoutes):
    """Conversations about listings."""

    NAME = "message"
    CONTROLLER = MessageController

    def _register(self, controller):
        self._private("/messages", "index", controller.index)
        self._private("/messages/<int:thread_id>", "show", controller.show)
        self._private("/messages/<int:thread_id>/send", "send", controller.send, POST)
        self._private("/messages/<int:thread_id>/new", "new", controller.new)
        self._private("/inquiries", "inquiries", controller.old_address)
