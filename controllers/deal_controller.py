from flask import abort, flash, g, redirect, request, url_for

from controllers.base_controller import BaseController
from models import Business, Deal


class DealController(BaseController):
    """My Deals: track deals and the listings you posted."""

    NAME = "deal"

    def _register_routes(self):
        self._route("/deals", "index", self._login_required(self.index))
        self._route("/deals/<int:deal_id>/status", "status",
                    self._login_required(self.status), ("POST",))

    def index(self):
        deals = Deal.all_for(g.user.id)
        return self._render("deals.html",
                            buying=[d for d in deals if d.buyer_id == g.user.id],
                            selling=[d for d in deals if d.seller_id == g.user.id],
                            listings=Business.listed_by(g.user.id))

    def status(self, deal_id):
        self._verify_csrf()
        deal = Deal.find_for(deal_id, g.user.id)
        if deal is None:
            abort(404)
        new_status = request.form.get("status", "")
        if new_status not in deal.next_statuses(g.user.id):
            abort(400, "That change is not allowed for this deal.")
        if deal.set_status(new_status):
            flash("Deal updated.", "success")
        else:
            flash("The deal changed meanwhile. Check it and try again.", "error")
        if request.form.get("back") == "chat":
            return redirect(url_for("message.thread", deal_id=deal.id))
        return redirect(url_for("deal.index"))
