from flask import abort, g, redirect, render_template, url_for

from app.controllers.base_controller import BaseController
from app.models import MessageThread, Notification
from app.models.utils.validators import Validator


class MessageController(BaseController):
    """Conversations between buyers and sellers."""

    @staticmethod
    def _load(thread_id):
        thread = MessageThread.find_for(thread_id, g.user.id)
        if thread is None:
            abort(404)  # the same answer for "not yours" and "does not exist"
        return thread

    def index(self):
        return self._render("messages/index.html", threads=MessageThread.for_user(g.user.id), thread=None)

    def show(self, thread_id):
        thread = self._load(thread_id)
        thread.mark_read(g.user.id)
        return self._render("messages/index.html", threads=MessageThread.for_user(g.user.id), thread=thread,
                            messages=thread.messages())

    def send(self, thread_id):
        self._verify_csrf()
        thread = self._load(thread_id)
        data = self._input()
        errors = Validator.reply(data)
        if errors:
            return self._fail(errors)
        thread.reply(g.user.id, data["body"])
        if not thread.unread_for_other():  # one note until they have read it, not one for every line
            Notification.send(thread.other_id, "message", "You have a new message",
                              url_for("message.show", thread_id=thread.id), f"{g.user.full_name}: {thread.title}")
        return self._ok(message="Message sent.")

    def new(self, thread_id):
        """What was written since the last message on the screen. Asked for every few seconds."""
        thread = self._load(thread_id)
        messages = thread.messages(after=max(self._int_arg("after", 0), 0) or -1)
        if messages:
            thread.mark_read(g.user.id)
        return self._ok(html=render_template("messages/_bubbles.html", messages=messages),
                        last=messages[-1]["id"] if messages else None)

    def old_address(self):
        return redirect(url_for("message.index"))
