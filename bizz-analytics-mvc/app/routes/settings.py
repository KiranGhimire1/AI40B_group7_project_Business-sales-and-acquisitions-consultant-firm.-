
"""Settings routes: notification preferences."""

from flask import Blueprint, jsonify, render_template, request, g

from app.controllers.settings_controller import SettingsController
from app.routes.profile import fresh_user
from app.utils.decorators import login_required


bp = Blueprint("settings", __name__)


@bp.get("/settings")
@login_required
def settings_page():
    return render_template(
        "settings.html",
        user=fresh_user(),
        active="settings",
    )


@bp.route("/api/settings", methods=["PUT"])
@login_required
def update_settings():
    data = request.get_json(silent=True) or {}

    result = SettingsController.update_preference(
        g.user["id"],
        data.get("key"),
        data.get("value"),
    )

    if not result["success"]:
        return jsonify(error=result["error"]), 400

    return jsonify(
        message=result["message"],
        key=result["key"],
        value=result["value"],
    )
