from flask import abort, flash, g, redirect, request, url_for

from controllers.base_controller import BaseController
from models import Deal, Message
from utils.validators import Validator


class MessageController(BaseController):
    """Inbox and chat between buyer and seller."""

    NAME = "message"

    def _register_routes(self):
        self._route("/messages", "inbox", self._login_required(self.inbox))
        self._route("/messages/<int:deal_id>", "thread",
                    self._login_required(self.thread), ("GET", "POST"))

    def inbox(self):
        return self._render("inbox.html", deals=Deal.all_for(g.user.id))

    def thread(self, deal_id):
        deal = Deal.find_for(deal_id, g.user.id)
        if deal is None:
            abort(404)
        if request.method == "POST":
            self._verify_csrf()
            body = request.form.get("body", "").strip()
            errors = Validator.message(body)
            if errors:
                flash(errors["body"], "error")
            else:
                Message.send(deal.id, g.user.id, body)
            return redirect(url_for("message.thread", deal_id=deal.id))
        messages = Message.thread(deal.id, g.user.id)  # marks as read, so load the list after
        return self._render("thread.html", deal=deal, messages=messages,
                            deals=Deal.all_for(g.user.id))
