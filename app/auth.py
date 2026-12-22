"""
=============================================================
  Decorators: login_required and admin_required
=============================================================
  - A decorator wraps a function and runs a check BEFORE it.
  - @wraps(f) keeps the original function name, so Flask
    endpoint names stay correct (dashboard, not "decorated").
  - They reuse BaseController, so the check is the same one
    every controller uses (a login that still exists in the
    database, and a friendly 503 when MySQL is down).
=============================================================
"""

from functools import wraps
from flask import flash, redirect, url_for

from app.controllers.base_controller import BaseController


def login_required(f):
    """Only a logged-in user may open the page."""
    @wraps(f)
    def decorated(*args, **kwargs):
        denied = BaseController().login_required()
        if denied:
            return denied
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Only a logged-in admin may open the page."""
    @wraps(f)
    def decorated(*args, **kwargs):
        controller = BaseController()
        denied = controller.login_required()
        if denied:
            return denied
        if controller.get_current_role() != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("auth.dashboard"))
        return f(*args, **kwargs)
    return decorated
