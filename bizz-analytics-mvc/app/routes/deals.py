
"""US-11: My Deals API routes."""

from flask import Blueprint, g, jsonify, request

from app.controllers.deal_controller import DealController
from app.utils.decorators import login_required

bp = Blueprint("deals", __name__)


def response(result, error, status):
    """Return a consistent JSON API response."""

    if error:
        return jsonify(error=error[0]), status

    return jsonify(result), status


@bp.route("/api/deals/sellers", methods=["GET"])
@login_required
def available_sellers():
    """Return registered sellers for buyer deal requests."""

    result, error, status = DealController.get_sellers(g.user)
    return response(result, error, status)


@bp.route("/api/deals", methods=["GET", "POST"])
@login_required
def deals_collection():
    """Retrieve deals or create a buyer deal request."""

    if request.method == "GET":
        result, error, status = DealController.get_all(g.user)
    else:
        result, error, status = DealController.create(
            g.user,
            request.get_json(silent=True) or {},
        )

    return response(result, error, status)


@bp.route("/api/deals/<int:deal_id>/response", methods=["PATCH"])
@login_required
def deal_response(deal_id):
    result, error, status = DealController.respond(
        g.user,
        deal_id,
        request.get_json(silent=True) or {},
    )
    return response(result, error, status)


@bp.route("/api/deals/<int:deal_id>/progress", methods=["PATCH"])
@login_required
def deal_progress(deal_id):
    result, error, status = DealController.update_progress(
        g.user,
        deal_id,
        request.get_json(silent=True) or {},
    )
    return response(result, error, status)


@bp.route("/api/deals/<int:deal_id>/confirm", methods=["POST"])
@login_required
def confirm_deal(deal_id):
    result, error, status = DealController.confirm_completion(
        g.user,
        deal_id,
    )
    return response(result, error, status)


@bp.route("/api/deals/<int:deal_id>/cancel", methods=["POST"])
@login_required
def cancel_deal(deal_id):
    result, error, status = DealController.cancel(
        g.user,
        deal_id,
    )
    return response(result, error, status)
