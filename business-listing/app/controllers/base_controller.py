import hmac
import math
from functools import wraps

from flask import abort, g, jsonify, redirect, render_template, request, session, url_for


class BaseController:
    """Parent of every controller: shares the sign-in, CSRF and JSON helpers. The addresses are in app/routes."""

    CHOICES = {"theme": ("dark", "light"), "lang": ("en", "ne")}  # the first one is the default

    @classmethod
    def preferences(cls):
        """{"theme": ..., "lang": ...} of this visitor. They are cookies, so they also work before the sign-in."""
        return {name: request.cookies.get(name) if request.cookies.get(name) in choices else choices[0]
                for name, choices in cls.CHOICES.items()}

    # ---------- rendering / responses ----------
    @staticmethod
    def _render(template, **context):
        return render_template(template, **context)

    @staticmethod
    def _ok(status=200, **payload):
        return jsonify(ok=True, **payload), status

    @staticmethod
    def _fail(errors=None, message="Please fix the highlighted fields.", status=400):
        return jsonify(ok=False, errors=errors or {}, message=message), status

    @staticmethod
    def _wants_json():
        return request.is_json or request.headers.get("X-Requested-With") == "fetch"

    @staticmethod
    def _input():
        """Form data from either a JSON body (fetch) or a normal HTML form."""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return request.form.to_dict()
        return {key: "" if value is None else str(value) for key, value in data.items()}

    @staticmethod
    def _int_arg(name, default=None):
        try:
            value = int(request.args.get(name, ""))
        except ValueError:
            return default
        return value if abs(value) <= 1_000_000_000 else default  # keeps LIMIT/OFFSET in MySQL's range

    @staticmethod
    def _float_arg(name):
        try:
            value = float(request.args.get(name, "").replace(",", ""))
        except ValueError:
            return None
        return value if math.isfinite(value) else None  # "nan" and "inf" are not prices

    # ---------- security ----------
    @staticmethod
    def _safe_path(target):
        """The address when it is one of ours, else None. Nobody can send people to another site with it."""
        is_local = (target.startswith("/") and not target.startswith("//") and "\\" not in target
                    and target.isprintable())
        return target if is_local else None

    @staticmethod
    def _verify_csrf():
        sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        expected = session.get("csrf", "")
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            abort(400, "Invalid or missing security token. Reload the page and try again.")

    @staticmethod
    def _client_ip():
        return request.remote_addr

    def admin_required(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not g.user.is_admin:
                abort(403)
            return view(*args, **kwargs)
        return self.login_required(wrapper)

    def login_required(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if g.user is None:
                if self._wants_json():
                    return jsonify(ok=False, message="Please sign in again."), 401
                return redirect(url_for("auth.login", next=request.path))
            return view(*args, **kwargs)
        return wrapper
