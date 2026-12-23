"""US-16 Calendar: the /calendar page and the JSON API behind it."""
from flask import Blueprint, g, jsonify, render_template, request

from routes.profile import fresh_user
from services import meeting_service as ms
from utils.decorators import login_required

bp = Blueprint("meetings", __name__)


@bp.route("/calendar")
@login_required
def calendar_page():
    return render_template("calendar.html", title="Calendar", active="calendar", user=fresh_user())



def _error(message, status=400):
    return jsonify(error=message), status


# ---------------------------------------------------------------- list
@bp.get("/api/meetings")
@login_required
def api_list():
    try:
        rows = ms.list_meetings(g.user, request.args.get("start"), request.args.get("end"))
    except ms.MeetingError as exc:
        return _error(str(exc))
    return jsonify(meetings=rows)