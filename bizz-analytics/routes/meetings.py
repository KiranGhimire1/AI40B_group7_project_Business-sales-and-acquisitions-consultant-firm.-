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



# ---------------------------------------------------------------- create
@bp.post("/api/meetings")
@login_required
def api_create():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title") or "").strip()
    if not title:
        return _error("A title is required.")
    try:
        start, end = ms.parse_range(data)
    except ms.MeetingError as exc:
        return _error(str(exc))
    fields = {"title": title, "description": str(data.get("description") or ""),
              "attendee_email": str(data.get("attendee_email") or ""),
              "start_at": start, "end_at": end}
    return jsonify(meeting=ms.create_meeting(g.user["id"], fields)), 201




# ---------------------------------------------------------------- reschedule / cancel
def _own_or_404(meeting_id):
    """Only the organiser may change a meeting; anyone else just gets 'not found'."""
    return ms.get_owned(meeting_id, g.user["id"])


@bp.patch("/api/meetings/<int:meeting_id>")
@login_required
def api_reschedule(meeting_id):
    row = _own_or_404(meeting_id)
    if row is None:
        return _error("Meeting not found.", 404)
        row = _own_or_404(meeting_id)
    if row is None:
        return _error("Meeting not found.", 404)
    if row["status"] == "cancelled":
        return _error("A cancelled meeting cannot be changed.", 409)
    data = request.get_json(silent=True) or {}
    data = request.get_json(silent=True) or {}
    try:
        start, end = ms.parse_range(data)
    except ms.MeetingError as exc:
        return _error(str(exc))
    return jsonify(meeting=ms.reschedule_meeting(meeting_id, g.user["id"], start, end))



@bp.post("/api/meetings/<int:meeting_id>/cancel")
@login_required
def api_cancel(meeting_id):
    if _own_or_404(meeting_id) is None:
        return _error("Meeting not found.", 404)
    return jsonify(meeting=ms.cancel_meeting(meeting_id, g.user["id"]))

