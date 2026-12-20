
"""Routes for reporting consultant reviews."""

from flask import Blueprint, flash, g, redirect, request, url_for

from app.controllers.review_report_controller import submit_review_report
from app.database.db import query_one
from app.utils.decorators import login_required

bp = Blueprint("review_reports", __name__)


@bp.route("/reviews/<int:review_id>/report", methods=["POST"])
@login_required
def report_review(review_id):
    """Allow a logged-in user to report an inappropriate review."""

    review = query_one(
        """
        SELECT consultant_id
        FROM consultant_reviews
        WHERE id = ?
        """,
        (review_id,),
    )

    if not review:
        flash("Review not found.", "error")
        return redirect(url_for("consultants.directory"))

    reason = request.form.get("reason", "")
    description = request.form.get("description", "")

    success, message = submit_review_report(
        review_id,
        g.user["id"],
        reason,
        description,
    )

    flash(message, "success" if success else "error")

    return redirect(
        url_for(
            "consultants.profile",
            consultant_id=review["consultant_id"],
        )
    )
