from app.controllers import ListingController
from app.routes.base_routes import GET_AND_POST, POST, BaseRoutes


class ListingRoutes(BaseRoutes):
    """Listings, watchlist and inquiries."""

    NAME = "listing"
    CONTROLLER = ListingController

    def _register(self, controller):
        self._public("/listings", "index", controller.index)
        self._public("/api/listings", "search", controller.search)
        self._public("/listings/<int:listing_id>", "show", controller.show)
        self._private("/listings/new", "create", controller.create, GET_AND_POST)
        self._private("/listings/<int:listing_id>/edit", "edit", controller.edit, GET_AND_POST)
        self._private("/listings/<int:listing_id>/delete", "delete", controller.delete, POST)
        self._private("/listings/<int:listing_id>/inquire", "inquire", controller.inquire, POST)
        self._private("/api/listings/<int:listing_id>/watch", "watch", controller.watch, POST)
        self._private("/my-listings", "mine", controller.mine)
        self._private("/watchlist", "watchlist", controller.watchlist)
        self._private("/inquiries", "inquiries", controller.inquiries)
