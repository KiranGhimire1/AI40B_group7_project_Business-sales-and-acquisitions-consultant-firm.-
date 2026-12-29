from itertools import groupby

from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import Deal, DiligenceItem, Listing, Notification
from app.models.services.checklist_template import ChecklistTemplate
from app.models.utils.validators import Validator


class ChecklistController(BaseController):
    """Due diligence: the buyer checks the business step by step, and both sides write notes."""

    @staticmethod
    def _load(deal_id):
        """The deal, once due diligence has started. Only its buyer and seller get here."""
        deal = Deal.find_for(deal_id, g.user.id)
        if deal is None or not deal.has_checklist:
            abort(404)
        return deal

    def _load_item(self, deal_id, item_id):
        self._verify_csrf()
        deal = self._load(deal_id)
        item = DiligenceItem.find_in(deal.id, item_id)
        if item is None:
            abort(404)
        if deal.stage not in Deal.CHECKING:
            abort(403)  # after the sale the list is only for reading
        return deal, item

    def show(self, deal_id):
        deal = self._load(deal_id)
        DiligenceItem.start(deal.id, ChecklistTemplate.build(Listing.find_by_id(deal.listing_id).category_name))
        items = DiligenceItem.of_deal(deal.id)
        groups = [(name, list(group)) for name, group in groupby(items, key=lambda item: item.category)]
        return self._render("deals/checklist.html", deal=deal, groups=groups, notes=DiligenceItem.notes_of_deal(deal.id),
                            done=sum(item.is_done for item in items), total=len(items),
                            can_tick=deal.side_of(g.user.id) == "buyer" and deal.stage in Deal.CHECKING,
                            is_open=deal.stage in Deal.CHECKING)

    def tick(self, deal_id, item_id):
        deal, item = self._load_item(deal_id, item_id)
        if deal.side_of(g.user.id) != "buyer":
            abort(403)
        item.tick(self._input().get("done", "").lower() in ("1", "true"))
        done, total = DiligenceItem.progress(deal.id)
        return self._ok(done=done, total=total)

    def note(self, deal_id, item_id):
        deal, item = self._load_item(deal_id, item_id)
        errors = Validator.short_text(request.form, "body", 500, "Write a note of up to 500 characters.")
        if errors:
            flash(errors["body"], "error")
        else:
            item.add_note(g.user.id, request.form["body"].strip())
            Notification.send(deal.other_id(g.user.id), "deal", "There is a new note in the checklist",
                              url_for("checklist.show", deal_id=deal.id, _anchor=f"item-{item.id}"), deal.title)
        return redirect(url_for("checklist.show", deal_id=deal.id, _anchor=f"item-{item.id}"))

    def add(self, deal_id):
        self._verify_csrf()
        deal = self._load(deal_id)
        if deal.side_of(g.user.id) != "buyer" or deal.stage not in Deal.CHECKING:
            abort(403)
        errors = Validator.short_text(request.form, "title", 120, "Write what to check, in up to 120 characters.")
        if errors:
            flash(errors["title"], "error")
        elif DiligenceItem.progress(deal.id)[1] >= 100:
            flash("The list is full.", "error")
        else:
            DiligenceItem.add(deal.id, request.form["title"].strip())
        return redirect(url_for("checklist.show", deal_id=deal.id, _anchor="own"))
