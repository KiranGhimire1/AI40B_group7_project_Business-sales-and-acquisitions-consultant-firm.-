
"""Routes for application pages."""

from flask import Blueprint, abort, redirect, render_template, url_for

from utils.decorators import login_required

bp = Blueprint("pages", __name__)

PAGES = {
    "home": "Home",
    "dashboard": "Dashboard",
    "listings": "Listings",
    "watchlist": "Watchlist",
    "dealroom": "Deal Room",
    "reports": "Reports",
}


@bp.route("/page/<name>")
@login_required
def placeholder(name):
    if name not in PAGES:
        abort(404)

    if name == "listings":                     # real page now lives in routes/listings.py
        return redirect(url_for("listings.browse"))

    from routes.profile import fresh_user
    user = fresh_user()

    if name == "watchlist":
        return render_template(
            "watchlist.html",
            title="Watchlist",
            active="watchlist",
            user=user
        )

    return render_template(
        "placeholder.html",
        title=PAGES[name],
        active=name,
        user=user
    )
