from flask import redirect, request, url_for

from app.controllers.base_controller import BaseController


class PreferenceController(BaseController):
    """Keeps the choice of theme and language in a cookie."""

    A_YEAR = 31536000

    def save(self):
        self._verify_csrf()
        reply = redirect(self._safe_path(request.form.get("next", "")) or url_for("home.index"))
        for name, choices in self.CHOICES.items():
            if request.form.get(name) in choices:
                reply.set_cookie(name, request.form[name], max_age=self.A_YEAR, samesite="Lax")
        return reply
