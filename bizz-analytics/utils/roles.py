"""role_required: login_required + the signed-in user must have one of the given roles.

Checked on the SERVER, so hiding a menu item is never the only protection.
"""
from functools import wraps

from flask import flash, g, jsonify, redirect, request, url_for

from utils.decorators import login_required


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def checked(*args, **kwargs):
            if g.user["role"] not in roles:
                if request.path.startswith("/api/"):
                    return jsonify(error="You do not have access to this."), 403
                flash("You do not have access to that page.", "error")
                return redirect(url_for("dashboard.dashboard_page"))
            return view(*args, **kwargs)
        return login_required(checked)
    return decorator