from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import ActivityLog, Deal, DiligenceItem, Listing, MessageThread, Notification, Payment
from app.models.deal import DealError
from app.models.utils.validators import Validator


class DealController(BaseController):
    """Offers, and the steps from an offer to a sold business."""

    @staticmethod
    def _load(deal_id):
        deal = Deal.find_for(deal_id, g.user.id)
        if deal is None:
            abort(404)
        return deal

    @staticmethod
    def _tell(deal, user_id, message):
        Notification.send(user_id, "deal", message, url_for("deal.show", deal_id=deal.id), deal.title)

    def index(self):
        return self._render("deals/index.html", deals=Deal.for_user(g.user.id))

    def show(self, deal_id):
        deal = self._load(deal_id)
        checked = DiligenceItem.progress(deal.id) if deal.has_checklist else None
        bill = Payment.deal_bill(deal)
        return self._render("deals/show.html", deal=deal, checked=checked, path=Deal.PATH, bill=bill,
                            advance=bill and Payment.paid_for(bill),
                            thread_id=MessageThread.about(deal.listing_id, deal.buyer_id), side=deal.side_of(g.user.id),
                            steps=deal.steps_for(g.user.id), events=deal.events())

    def offer(self, listing_id):
        self._verify_csrf()
        listing = Listing.find_by_id(listing_id)
        if listing is None or not (listing.is_public or listing.is_owned_by(g.user)):
            abort(404)
        data = self._input()
        errors = Validator.offer(data)
        if errors:
            return self._fail(errors)
        try:
            deal = Deal.make_offer(listing, g.user.id, Validator.to_number(data["offer"]), data.get("note", "").strip())
        except DealError as problem:
            return self._fail(message=str(problem))
        self._tell(deal, deal.seller_id, Deal.NEWS["offer"])
        ActivityLog.record(g.user.id, "offer_made", self._client_ip(), listing.title)
        return self._ok(message="Offer sent.", go=url_for("deal.show", deal_id=deal.id))

    def change_offer(self, deal_id):
        self._verify_csrf()
        deal = self._load(deal_id)
        data = self._input()
        errors = Validator.offer(data)
        if errors:
            return self._fail(errors)
        try:
            deal.change_offer(g.user.id, Validator.to_number(data["offer"]))
        except DealError as problem:
            return self._fail(message=str(problem))
        self._tell(deal, deal.seller_id, "The buyer changed the offer")
        return self._ok(message="Offer changed.", reload=True)

    def move(self, deal_id):
        self._verify_csrf()
        deal = self._load(deal_id)
        stage = request.form.get("stage", "")
        try:
            ended = deal.move(g.user.id, stage)
        except DealError as problem:
            flash(str(problem), "error")
        else:
            self._tell(deal, deal.other_id(g.user.id), Deal.NEWS[stage])
            for other in ended:
                self._tell(other, other.buyer_id, Deal.NEWS["declined"])
            ActivityLog.record(g.user.id, "deal_moved", self._client_ip(), f"{deal.title}: {Deal.STAGES[stage]}")
            flash("The deal was updated.", "success")
        return redirect(url_for("deal.show", deal_id=deal.id))
