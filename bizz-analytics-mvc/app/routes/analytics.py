"""US-19: Analytics dashboard and API routes."""

from flask import Blueprint, abort, g, jsonify, render_template, request

from app.controllers.analytics_controller import AnalyticsController
from app.utils.decorators import login_required

bp = Blueprint("analytics", __name__)


@bp.get("/analytics")
@login_required
def analytics_page():
    result, error = AnalyticsController.get_dashboard(
        g.user, request.args
    )

    if error:
        if g.user["role"] not in AnalyticsController.ALLOWED_ROLES:
            abort(403)
        abort(400, description=error)

    from app.routes.profile import fresh_user

    return render_template(
        "analytics.html",
        title="Analytics",
        active="analytics",
        user=fresh_user(),
        analytics=result,
    )


@bp.get("/api/analytics")
@login_required
def analytics_data():
    result, error = AnalyticsController.get_dashboard(
        g.user, request.args
    )

    if error:
        status = (
            403
            if g.user["role"] not in AnalyticsController.ALLOWED_ROLES
            else 400
        )
        return jsonify(error=error), status

    return jsonify(result)