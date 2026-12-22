"""Routes for consultant reviews."""

from flask import Blueprint, flash, g, redirect, request, url_for

from app.controllers.review_controller import submit_consultant_review
from app.models.consultant import Consultant
from app.utils.decorators import login_required


bp = Blueprint("reviews", __name__)


@bp.route(
    "/consultants/<int:consultant_id>/reviews",
    methods=["POST"],
)
@login_required
def create_review(consultant_id):
    """Submit a review for a consultant."""

    consultant = Consultant.get_by_id(consultant_id)

    if consultant is None:
        flash("Consultant not found.", "error")
        return redirect(url_for("consultants.directory"))

    if g.user["role"] != "buyer":
        flash("Only buyers can review consultants.", "error")
        return redirect(
            url_for("consultants.profile", consultant_id=consultant_id)
        )

    try:
        rating = int(request.form.get("rating", ""))
    except (TypeError, ValueError):
        rating = None

    comment = request.form.get("comment", "")

    success, message = submit_consultant_review(
        consultant_id,
        g.user["id"],
        rating,
        comment,
    )

    flash(message, "success" if success else "error")

    return redirect(
        url_for("consultants.profile", consultant_id=consultant_id)
    )