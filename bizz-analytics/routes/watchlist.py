
"""US-08: Buyer Watchlist API."""
from flask import Blueprint, g, jsonify, request

from database.db import execute, now_iso, query_one, get_db
from utils.decorators import login_required

bp = Blueprint("watchlist", __name__)

STAGES = [
    "Interested", "Negotiation", "Due Diligence",
    "Agreement", "Completed", "Cancelled"
]


@bp.route("/api/watchlist", methods=["GET", "POST"])
@login_required
def watchlist_collection():
    if g.user["role"] != "buyer":
        return jsonify(error="Buyer access only."), 403

    user_id = g.user["id"]

    if request.method == "GET":
        rows = get_db().execute(
            "SELECT * FROM watchlist_deals WHERE user_id = ? ORDER BY updated_at DESC",
            (user_id,)
        ).fetchall()
        return jsonify(deals=[dict(row) for row in rows])

    data = request.get_json(silent=True) or {}
    name = str(data.get("business_name", "")).strip()
    if not name:
        return jsonify(error="Business name is required."), 400

    stage = data.get("stage", "Interested")
    if stage not in STAGES:
        return jsonify(error="Invalid stage."), 400

    try:
        value = float(data.get("estimated_value", 0))
        if value < 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify(error="Invalid estimated value."), 400

    ts = now_iso()
    cur = execute(
        """INSERT INTO watchlist_deals
        (user_id, business_name, category, estimated_value, stage, notes, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, name, data.get("category", ""), value, stage,
         data.get("notes", ""), ts, ts)
    )

    deal = query_one(
        "SELECT * FROM watchlist_deals WHERE id = ? AND user_id = ?",
        (cur.lastrowid, user_id)
    )
    return jsonify(deal=dict(deal)), 201


@bp.route("/api/watchlist/<int:deal_id>", methods=["PATCH", "DELETE"])
@login_required
def watchlist_item(deal_id):
    if g.user["role"] != "buyer":
        return jsonify(error="Buyer access only."), 403

    user_id = g.user["id"]
    existing = query_one(
        "SELECT * FROM watchlist_deals WHERE id = ? AND user_id = ?",
        (deal_id, user_id)
    )
    if not existing:
        return jsonify(error="Deal not found."), 404

    if request.method == "DELETE":
        execute(
            "DELETE FROM watchlist_deals WHERE id = ? AND user_id = ?",
            (deal_id, user_id)
        )
        return jsonify(message="Deal deleted.")

    data = request.get_json(silent=True) or {}
    updates = {}

    for field in ("business_name", "category", "notes"):
        if field in data:
            updates[field] = str(data[field]).strip()

    if "stage" in data:
        if data["stage"] not in STAGES:
            return jsonify(error="Invalid stage."), 400
        updates["stage"] = data["stage"]

    if "estimated_value" in data:
        try:
            updates["estimated_value"] = float(data["estimated_value"])
            if updates["estimated_value"] < 0:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify(error="Invalid estimated value."), 400

    if not updates:
        return jsonify(error="No valid changes supplied."), 400

    updates["updated_at"] = now_iso()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    execute(
        f"UPDATE watchlist_deals SET {assignments} WHERE id = ? AND user_id = ?",
        (*updates.values(), deal_id, user_id)
    )

    updated = query_one(
        "SELECT * FROM watchlist_deals WHERE id = ? AND user_id = ?",
        (deal_id, user_id)
    )
    return jsonify(deal=dict(updated))
