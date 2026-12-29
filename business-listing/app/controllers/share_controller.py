from flask import abort

from app.controllers.base_controller import BaseController
from app.models import Listing


class ShareController(BaseController):
    """The page behind a share link: enough to be curious, without the private figures."""

    def show(self, listing_id):
        listing = Listing.find_by_id(listing_id)
        if listing is None or not listing.is_public:
            abort(404)
        return self._render("share/show.html", listing=listing, public_layout=True)
