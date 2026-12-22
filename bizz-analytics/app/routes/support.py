
"""US-05 Customer Support and US-06 Contact Us routes."""

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from app.controllers.support_controller import SupportController
from app.models.support_ticket import SupportTicket
from app.utils.decorators import login_required
from app.routes.profile import fresh_user

bp = Blueprint("support", __name__)


FAQS = [
    {
        "question": "How can I update my profile?",
        "answer": "Open Profile from the sidebar to view and update your account details."
    },
    {
        "question": "Where can I manage my account settings?",
        "answer": "Open Settings from the sidebar to access your account settings."
    },
    {
        "question": "How can I calculate a business valuation?",
        "answer": "Open the Valuation section and enter the business information requested by the calculator."
    },
    {
        "question": "Where can I view my watchlist?",
        "answer": "Open Watchlist from the sidebar to view the businesses you have added."
    },
    {
        "question": "How can I get help with an issue?",
        "answer": "Submit a support ticket through the Help Center and track its progress using your reference number."
    },
]


@bp.route("/support", methods=["GET"])
@login_required
def help_center():
    return render_template(
        "support.html",
        title="Help Center",
        active="help",
        user=fresh_user(),
        faqs=FAQS,
        tickets=SupportController.get_tickets(g.user["id"]),
        categories=SupportTicket.CATEGORIES,
    )


@bp.route("/support/tickets", methods=["POST"])
@login_required
def submit_ticket():
    success, result = SupportController.create_ticket(
        g.user["id"],
        request.form,
    )

    if not success:
        for message in result.values():
            flash(message, "error")
        return redirect(url_for("support.help_center"))

    flash(
        f"Your ticket was submitted successfully. Reference: {result['reference']}",
        "success",
    )
    return redirect(
        url_for(
            "support.ticket_detail",
            reference=result["reference"],
        )
    )


@bp.route("/support/tickets/<reference>")
@login_required
def ticket_detail(reference):
    ticket = SupportController.get_ticket(
        reference,
        g.user["id"],
    )

    if not ticket:
        return render_template(
            "placeholder.html",
            title="Ticket not found",
            active="help",
            user=fresh_user(),
            message="This ticket does not exist or does not belong to your account.",
        ), 404

    return render_template(
        "ticket_detail.html",
        title="Ticket Details",
        active="help",
        user=fresh_user(),
        ticket=ticket,
    )


@bp.route("/contact", methods=["GET", "POST"])
@login_required
def contact_us():
    if request.method == "POST":
        data = request.form.to_dict()
        data["category"] = "General"

        success, result = SupportController.create_ticket(
            g.user["id"],
            data,
        )

        if not success:
            for message in result.values():
                flash(message, "error")
        else:
            flash(
                f"Your message has been received. Reference: {result['reference']}",
                "success",
            )
            return redirect(
                url_for(
                    "support.ticket_detail",
                    reference=result["reference"],
                )
            )

    return render_template(
        "contact.html",
        title="Contact Us",
        active="contact",
        user=fresh_user(),
    )
