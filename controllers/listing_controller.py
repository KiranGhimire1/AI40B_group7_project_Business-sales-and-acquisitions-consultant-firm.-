from decimal import Decimal, InvalidOperation

from flask import abort, flash, g, redirect, request, session, url_for

from controllers.base_controller import BaseController
from models import Business, Deal, Message
from models.business import CATEGORIES
from utils.validators import Validator


class ListingController(BaseController):
    """Search, post, view and share business listings."""

    NAME = "listing"

    def _register_routes(self):
        self._route("/listings", "search", self._login_required(self.search))
        self._route("/listings/new", "new", self._login_required(self.new), ("GET", "POST"))
        self._route("/listings/<int:listing_id>", "detail", self._login_required(self.detail))
        self._route("/listings/<int:listing_id>/contact", "contact",
                    self._login_required(self.contact), ("POST",))
        self._route("/share/<token>", "shared", self.shared)  # public

    def search(self):
        filters = {k: request.args.get(k, "").strip()[:80]
                   for k in ("q", "category", "location", "min_price", "max_price")}
        listings = Business.search(
            filters["q"], filters["category"], filters["location"],
            self.__number(filters["min_price"]), self.__number(filters["max_price"]))
        return self._render("search.html", listings=listings, filters=filters,
                            categories=CATEGORIES)

    def new(self):
        if request.method == "GET":
            return self._render("listing_new.html", form={}, errors={}, categories=CATEGORIES)
        self._verify_csrf()
        form = request.form.to_dict()
        errors = Validator.listing(form, CATEGORIES)
        if errors:
            return self._render("listing_new.html", form=form, errors=errors,
                                categories=CATEGORIES), 400
        listing = Business.create(g.user.id, form)
        flash("Your listing is live.", "success")
        return redirect(url_for("listing.detail", listing_id=listing.id))

    def detail(self, listing_id):
        listing = Business.find_by_id(listing_id)
        if listing is None:
            abort(404)
        return self.__show(listing)

    def shared(self, token):
        listing = Business.find_by_token(token)
        if listing is None:
            abort(404)
        if g.user is None:
            session["return_to"] = listing.id  # come back here after logging in
        return self.__show(listing)

    def contact(self, listing_id):
        self._verify_csrf()
        listing = Business.find_by_id(listing_id)
        if listing is None:
            abort(404)
        if listing.seller_id == g.user.id or not listing.is_active:
            abort(400, "You cannot start a deal on this listing.")
        body = request.form.get("body", "").strip()
        if Validator.message(body):
            flash(Validator.message(body)["body"], "error")
            return redirect(url_for("listing.detail", listing_id=listing.id))
        deal_id = Deal.open_for(listing.id, g.user.id)
        Message.send(deal_id, g.user.id, body)
        flash("Message sent to the seller.", "success")
        return redirect(url_for("message.thread", deal_id=deal_id))

    def __show(self, listing):
        link = url_for("listing.shared", token=listing.share_token, _external=True)
        return self._render("listing.html", listing=listing, share_link=link)

    @staticmethod
    def __number(text):
        try:
            value = Decimal(text)
        except InvalidOperation:
            return None
        return value if value.is_finite() else None
