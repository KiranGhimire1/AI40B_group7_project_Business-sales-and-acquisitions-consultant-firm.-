from flask import flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import BuyerPreference, Category, Listing
from app.models.services import BuyerMatcher
from app.models.utils.validators import Validator


class MatchController(BaseController):
    """Businesses that suit a buyer, and buyers that suit a seller's listings."""

    def index(self):
        wish = BuyerPreference.for_user(g.user.id)
        form = {} if wish is None else {"locations": wish.locations, "categories": wish.categories, **{
            name: None if getattr(wish, name) is None else f"{getattr(wish, name):.0f}" for name in wish.NUMBERS}}
        return self._page(wish, form, {})

    def _page(self, wish, form, errors):
        matches = None
        if wish is not None and not wish.is_empty:
            matches = BuyerMatcher.listings_for(wish, Listing.open_to(g.user.id))
        others = BuyerPreference.others(g.user.id)
        own = [(listing, BuyerMatcher.buyers_for(listing, others)) for listing in Listing.by_seller(g.user.id)
               if listing.is_public and listing.status == "active"]
        return self._render("matches.html", form=form, errors=errors, matches=matches, own=own,
                            categories=Category.all())

    def save(self):
        self._verify_csrf()
        valid = Category.ids()
        chosen = {int(value) for value in request.form.getlist("categories") if value.isdigit()} & set(valid)
        form = request.form.to_dict()
        errors = Validator.buyer_preference(form)
        if errors:
            return self._page(BuyerPreference.for_user(g.user.id), {**form, "categories": chosen}, errors), 400
        BuyerPreference.save(g.user.id, chosen, form)
        flash("Saved. These are your matches.", "success")
        return redirect(url_for("match.index"))
