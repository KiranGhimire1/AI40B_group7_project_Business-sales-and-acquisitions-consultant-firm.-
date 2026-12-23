from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from app.controllers.listing_controller import ListingController
from app.utils.decorators import login_required

bp = Blueprint("listings", __name__)


@bp.get("/listings")
@login_required
def listing_directory():
    listings = ListingController.get_all()

    return render_template(
        "listings.html",
        title="Listings",
        active="listings",
        listings=listings,
        user=g.user
    )


@bp.get("/listings/<int:listing_id>")
@login_required
def listing_detail(listing_id):
    listing = ListingController.get_detail(
        listing_id,
        g.user["id"]
    )

    if listing is None:
        return "Listing not found.", 404

    return render_template(
        "listing_detail.html",
        title=listing["business_name"],
        active="listings",
        listing=listing,
        user=g.user
    )


@bp.post("/listings/<int:listing_id>/inquiry")
@login_required
def submit_listing_inquiry(listing_id):
    success, message = ListingController.submit_inquiry(
        g.user,
        listing_id,
        request.form.get("message", "")
    )

    flash(message, "success" if success else "error")

    if not success:
        return redirect(url_for("listings.listing_detail", listing_id=listing_id))

    return redirect(url_for("listings.listing_detail", listing_id=listing_id))