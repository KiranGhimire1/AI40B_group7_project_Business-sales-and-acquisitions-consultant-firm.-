from app.controllers import DocumentController
from app.routes.base_routes import POST, BaseRoutes


class DocumentRoutes(BaseRoutes):
    """Private files of listings."""

    NAME = "document"
    CONTROLLER = DocumentController

    def _register(self, controller):
        self._private("/documents", "index", controller.index)
        self._private("/documents", "upload", controller.upload, POST)
        self._private("/documents/<int:document_id>", "open", controller.open)
        self._private("/documents/<int:document_id>/access", "access", controller.access, POST)
        self._private("/documents/<int:document_id>/delete", "delete", controller.delete, POST)
