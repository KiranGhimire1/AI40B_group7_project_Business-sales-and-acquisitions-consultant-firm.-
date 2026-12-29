from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import ActivityLog, Deal, Meeting, Notification, Payment
from app.models.payment import PaymentError


class PaymentController(BaseController):
    """Test payments with the look of eSewa and Khalti. No real money moves and no account details are asked."""

    def index(self):
        return self._render("payments/index.html", payments=Payment.for_user(g.user.id))

    # ---------- what is to pay ----------
    @staticmethod
    def _deal_bill(deal_id):
        deal = Deal.find_for(deal_id, g.user.id)
        return deal and Payment.deal_bill(deal)

    @staticmethod
    def _meeting_bill(meeting_id, consultant_id):
        meeting = Meeting.find_for(meeting_id, g.user.id)
        return next((bill for bill in (Payment.meeting_bills(meeting) if meeting else [])
                     if bill["payee_id"] == consultant_id), None)

    def _choose(self, bill):
        """The page with the bill and, once a wallet is chosen, the way to its test page."""
        if not bill or bill["payer_id"] != g.user.id:
            abort(404)
        paid = Payment.paid_for(bill)
        if paid:
            return redirect(url_for("payment.show", payment_id=paid.id))
        if request.method == "GET":
            return self._render("payments/new.html", bill=bill, methods=Payment.METHODS)
        self._verify_csrf()
        if request.form.get("method") not in Payment.METHODS:
            flash("Choose how you want to pay.", "error")
            return redirect(request.path)
        return redirect(url_for("payment.checkout", payment_id=Payment.start(bill, request.form["method"])))

    def for_deal(self, deal_id):
        return self._choose(self._deal_bill(deal_id))

    def for_meeting(self, meeting_id, consultant_id):
        return self._choose(self._meeting_bill(meeting_id, consultant_id))

    # ---------- paying ----------
    @staticmethod
    def _load(payment_id):
        payment = Payment.find_for(payment_id, g.user.id)
        if payment is None:
            abort(404)
        return payment

    def checkout(self, payment_id):
        payment = self._load(payment_id)
        if payment.status != "pending":
            return redirect(url_for("payment.show", payment_id=payment.id))
        return self._render("payments/checkout.html", payment=payment)

    def finish(self, payment_id):
        self._verify_csrf()
        payment = self._load(payment_id)
        paid = request.form.get("result") == "paid"
        bill = self._deal_bill(payment.deal_id) if payment.deal_id else self._meeting_bill(payment.meeting_id, payment.payee_id)
        try:
            if paid and (not bill or bill["amount"] != float(payment.amount)):
                payment.finish(False)
                raise PaymentError("The bill has changed. Open it again to pay.")
            payment.finish(paid)
        except PaymentError as problem:
            flash(str(problem), "error")
        else:
            if paid:
                Notification.send(payment.payee_id, "payment", "You received a test payment",
                                  url_for("payment.show", payment_id=payment.id), f"{payment.payer_name}: {payment.title}")
                ActivityLog.record(g.user.id, "payment_made", self._client_ip(), payment.reference)
        return redirect(url_for("payment.show", payment_id=payment.id))

    def show(self, payment_id):
        payment = self._load(payment_id)
        again = (url_for("payment.for_deal", deal_id=payment.deal_id) if payment.deal_id else
                 url_for("payment.for_meeting", meeting_id=payment.meeting_id, consultant_id=payment.payee_id)
                 if payment.meeting_id else None)
        return self._render("payments/show.html", payment=payment, again=again)
