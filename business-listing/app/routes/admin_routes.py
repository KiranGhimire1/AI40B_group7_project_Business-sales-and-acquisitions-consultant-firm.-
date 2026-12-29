from app.controllers import AdminController
from app.routes.base_routes import POST, BaseRoutes


class AdminRoutes(BaseRoutes):
    """Pages for administrators."""

    NAME = "admin"
    CONTROLLER = AdminController

    def _register(self, controller):
        self._admin("/admin", "index", controller.index)
        self._admin("/admin/users", "users", controller.users)
        self._admin("/admin/users/<int:user_id>/active", "set_active", controller.set_active, POST)
        self._admin("/admin/support", "support", controller.support)
        self._admin("/admin/reviews", "reviews", controller.reviews)
        self._admin("/admin/reviews/<int:review_id>", "settle_review", controller.settle_review, POST)
        self._admin("/admin/listings", "listings", controller.listings)
        self._admin("/admin/listings/<int:listing_id>/decide", "decide", controller.decide, POST)
