from app.controllers import NdaController
from app.routes.base_routes import POST, BaseRoutes


class NdaRoutes(BaseRoutes):
    """Confidentiality agreements."""

    NAME = "nda"
    CONTROLLER = NdaController

    def _register(self, controller):
        self._private("/ndas", "index", controller.index)
        self._private("/listings/<int:listing_id>/nda", "show", controller.show)
        self._private("/listings/<int:listing_id>/nda", "sign", controller.sign, POST)
