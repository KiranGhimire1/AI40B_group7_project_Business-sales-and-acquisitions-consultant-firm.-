
"""Routes for US-17: Consultant Profiles."""

from flask import Blueprint, render_template, request, abort, g

from app.controllers.consultant_controller import (
    get_consultant_directory,
    get_consultant_profile,
)
from app.controllers.review_controller import get_consultant_reviews
from app.routes.profile import fresh_user
from app.utils.decorators import login_required


bp = Blueprint("consultants", __name__)


@bp.route("/consultants")
@login_required
def directory():
    """Display the consultant directory with optional filters."""

    specialization = request.args.get("specialization", "").strip()
    industry = request.args.get("industry", "").strip()
    q = request.args.get("q", "").strip()

    data = get_consultant_directory(
        specialization=specialization or None,
        industry=industry or None,
        search=q or None,
    )

    return render_template(
        "consultants/directory.html",
        user=fresh_user(),
        active="consultants",
        **data,
    )


@bp.route("/consultants/<int:consultant_id>")
@login_required
def profile(consultant_id):
    """Display an individual consultant profile."""

    consultant = get_consultant_profile(consultant_id)

    if consultant is None:
        abort(404)

    buyer_id = (
        g.user["id"]
        if g.user["role"] == "buyer"
        else None
    )

    review_data = get_consultant_reviews(
        consultant_id,
        buyer_id,
    )

    return render_template(
        "consultants/profile.html",
        user=fresh_user(),
        active="consultants",
        consultant=consultant,
        **review_data,
    )
