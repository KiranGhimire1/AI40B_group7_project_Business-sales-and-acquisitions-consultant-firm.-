
"""US-08: Buyer Watchlist Routes."""

from flask import Blueprint, g, jsonify, request

from app.utils.decorators import login_required
from app.controllers.watchlist_controller import WatchlistController

bp = Blueprint("watchlist", __name__)


@bp.route("/api/watchlist", methods=["GET", "POST"])
@login_required
def watchlist_collection():
    if request.method == "GET":
        result, error, status = WatchlistController.get_all(g.user)

    else:
        result, error, status = WatchlistController.create(
            g.user,
            request.get_json(silent=True) or {},
        )

    if error:
        return jsonify(error=error[0]), status

    return jsonify(result), status


@bp.route("/api/watchlist/<int:deal_id>", methods=["PATCH", "DELETE"])
@login_required
def watchlist_item(deal_id):
    if request.method == "DELETE":
        result, error, status = WatchlistController.delete(
            g.user,
            deal_id,
        )

    else:
        result, error, status = WatchlistController.update(
            g.user,
            deal_id,
            request.get_json(silent=True) or {},
        )

    if error:
        return jsonify(error=error[0]), status

    return jsonify(result), status
