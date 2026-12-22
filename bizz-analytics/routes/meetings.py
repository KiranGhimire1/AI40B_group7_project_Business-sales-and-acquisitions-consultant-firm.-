"""US-16 Calendar: the /calendar page and the JSON API behind it."""
from flask import Blueprint, render_template

from routes.profile import fresh_user
from utils.decorators import login_required

bp = Blueprint("meetings", __name__)


@bp.route("/calendar")
@login_required
def calendar_page():
    return render_template("calendar.html", title="Calendar", active="calendar", user=fresh_user())