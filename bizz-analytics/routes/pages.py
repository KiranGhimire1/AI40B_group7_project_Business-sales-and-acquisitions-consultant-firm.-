"""Placeholders for sidebar pages that other team members are building."""
from flask import Blueprint, abort, render_template

from utils.decorators import login_required

bp = Blueprint("pages", __name__)

PAGES = {
    "home": "Home", "dashboard": "Dashboard", "listings": "Listings",
    "watchlist": "Watchlist", "dealroom": "Deal Room", "reports": "Reports",
}


@bp.route("/page/<name>")
@login_required
def placeholder(name):
    if name not in PAGES:
        abort(404)
    from routes.profile import fresh_user
    return render_template("placeholder.html", title=PAGES[name], active=name, user=fresh_user())
