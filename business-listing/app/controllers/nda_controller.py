from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import ActivityLog, Listing, NdaSignature, Notification
from app.models.utils.validators import Validator


class NdaController(BaseController):
    """Confidentiality agreements: read, sign and look back."""

    def index(self):
        return self._render("nda/index.html", signed=NdaSignature.signed_by(g.user.id),
                            received=NdaSignature.received_by(g.user.id))

    @staticmethod
    def _load(listing_id):
        """The listing and the signature of this person. A signed agreement can always be read again."""
        listing = Listing.find_by_id(listing_id)
        signature = NdaSignature.for_listing_and_user(listing_id, g.user.id)
        if listing is None or not (listing.is_public or signature or listing.is_owned_by(g.user)):
            abort(404)
        return listing, signature

    def _page(self, listing, signature, errors, status=200):
        return self._render("nda/sign.html", listing=listing, signature=signature, errors=errors,
                            terms=NdaSignature.TERMS), status

    def show(self, listing_id):
        return self._page(*self._load(listing_id), {})

    def sign(self, listing_id):
        self._verify_csrf()
        listing, signature = self._load(listing_id)
        if listing.is_owned_by(g.user):
            abort(403)
        errors = {} if signature else Validator.nda(request.form, g.user.full_name)
        if errors:
            return self._page(listing, signature, errors, 400)
        if NdaSignature.sign(listing.id, g.user.id, request.form.get("signature", "").strip(), self._client_ip()):
            Notification.send(listing.seller_id, "document", "A buyer signed your NDA", url_for("nda.index"),
                              f"{g.user.full_name}: {listing.title}")
            ActivityLog.record(g.user.id, "nda_signed", self._client_ip(), listing.title)
            flash("Signed. You can now open the documents the seller shares with you.", "success")
        return redirect(url_for("nda.show", listing_id=listing.id))
