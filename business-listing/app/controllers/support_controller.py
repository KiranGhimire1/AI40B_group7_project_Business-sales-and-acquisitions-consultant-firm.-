from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import Notification, SupportTicket, User
from app.models.utils.validators import Validator


class SupportController(BaseController):
    """Customer support: people ask, administrators answer."""

    @staticmethod
    def _load(ticket_id):
        """The person who asked and the administrators can open a ticket."""
        ticket = SupportTicket.find_by_id(ticket_id)
        if ticket is None or not (ticket.user_id == g.user.id or g.user.is_admin):
            abort(404)
        return ticket

    def _page(self, form, errors, status=200):
        return self._render("support/index.html", tickets=SupportTicket.for_user(g.user.id), form=form, errors=errors,
                            categories=SupportTicket.CATEGORIES), status

    def index(self):
        return self._page({}, {})

    @staticmethod
    def _tell_team(ticket, message):
        for admin_id in User.admin_ids():
            Notification.send(admin_id, "support", message, url_for("support.show", ticket_id=ticket.id),
                              f"{ticket.full_name}: {ticket.subject}")

    def ask(self):
        self._verify_csrf()
        errors = Validator.ticket(request.form, SupportTicket.CATEGORIES)
        if errors:
            return self._page(request.form, errors, 400)
        ticket = SupportTicket.ask(g.user.id, request.form["subject"].strip(), request.form["category"],
                                   request.form["body"].strip())
        self._tell_team(ticket, "There is a new support question")
        flash("Sent. We answer here and tell you with the bell.", "success")
        return redirect(url_for("support.show", ticket_id=ticket.id))

    def show(self, ticket_id):
        ticket = self._load(ticket_id)
        return self._render("support/show.html", ticket=ticket, replies=ticket.replies())

    def reply(self, ticket_id):
        self._verify_csrf()
        ticket = self._load(ticket_id)
        errors = Validator.short_text(request.form, "body", 2000, "Write a message of up to 2,000 characters.")
        if errors:
            flash(errors["body"], "error")
            return redirect(url_for("support.show", ticket_id=ticket.id))
        ticket.reply(g.user.id, request.form["body"].strip())
        if g.user.id == ticket.user_id:
            self._tell_team(ticket, "There is a new reply to a support question")
        else:
            Notification.send(ticket.user_id, "support", "Support has answered you",
                              url_for("support.show", ticket_id=ticket.id), ticket.subject)
        return redirect(url_for("support.show", ticket_id=ticket.id))

    def close(self, ticket_id):
        self._verify_csrf()
        self._load(ticket_id).close()
        flash("The question is closed. Write again to open it.", "success")
        return redirect(url_for("support.show", ticket_id=ticket_id))
