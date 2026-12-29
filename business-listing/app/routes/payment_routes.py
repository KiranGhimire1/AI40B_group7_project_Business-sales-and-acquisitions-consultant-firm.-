from app.controllers import PaymentController
from app.routes.base_routes import GET_AND_POST, POST, BaseRoutes


class PaymentRoutes(BaseRoutes):
    """Test payments."""

    NAME = "payment"
    CONTROLLER = PaymentController

    def _register(self, controller):
        self._private("/payments", "index", controller.index)
        self._private("/payments/deal/<int:deal_id>", "for_deal", controller.for_deal, GET_AND_POST)
        self._private("/payments/meeting/<int:meeting_id>/<int:consultant_id>", "for_meeting", controller.for_meeting,
                      GET_AND_POST)
        self._private("/payments/<int:payment_id>", "show", controller.show)
        self._private("/payments/<int:payment_id>/checkout", "checkout", controller.checkout)
        self._private("/payments/<int:payment_id>/checkout", "finish", controller.finish, POST)
