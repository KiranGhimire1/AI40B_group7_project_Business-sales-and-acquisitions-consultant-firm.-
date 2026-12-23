import hmac
import math
from abc import ABC, abstractmethod
from functools import wraps

from flask import (Blueprint, abort, g, jsonify, redirect, render_template,
                   request, session, url_for)


class BaseController(ABC):
    """Parent of every controller: owns a Blueprint and shares auth / CSRF / JSON helpers."""

    NAME = ""
    URL_PREFIX = ""

    def __init__(self):
        self._blueprint = Blueprint(self.NAME, __name__, url_prefix=self.URL_PREFIX)
        self._register_routes()

    @property
    def blueprint(self):
        return self._blueprint

    @abstractmethod
    def _register_routes(self):
        """Subclasses attach their URLs here with self._route(...)."""

    def _route(self, rule, endpoint, view, methods=("GET",)):
        self._blueprint.add_url_rule(rule, endpoint, view, methods=list(methods))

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
    def _verify_csrf():
        sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        expected = session.get("csrf", "")
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            abort(400, "Invalid or missing security token. Reload the page and try again.")

    @staticmethod
    def _client_ip():
        return request.remote_addr

    def _login_required(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if g.user is None:
                if self._wants_json():
                    return jsonify(ok=False, message="Please sign in again."), 401
                return redirect(url_for("auth.login", next=request.path))
            return view(*args, **kwargs)
        return wrapper
