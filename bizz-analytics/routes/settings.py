"""Settings screen: notification preferences + session (logout) controls."""
from flask import Blueprint, jsonify, render_template, request

from database.db import execute, now_iso
from routes.profile import fresh_user
from utils.decorators import login_required

bp = Blueprint("settings", __name__)

PREF_COLUMNS = {"offers": "notify_offers", "deals": "notify_deals", "marketing": "notify_marketing"}


@bp.route("/settings")
@login_required
def settings_page():
    return render_template("settings.html", user=fresh_user(), active="settings")


@bp.route("/api/settings", methods=["PUT"])
@login_required
def update_settings():
    from flask import g
    data = request.get_json(silent=True) or {}
    key, value = data.get("key"), data.get("value")
    if key not in PREF_COLUMNS or not isinstance(value, bool):
        return jsonify(error="Invalid setting."), 400
    execute(f"UPDATE users SET {PREF_COLUMNS[key]}=?, updated_at=? WHERE id=?",
            (int(value), now_iso(), g.user["id"]))
    return jsonify(message="Preference saved.", key=key, value=value)
