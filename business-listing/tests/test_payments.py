"""Test payments: the bill, the wallet page, and that nothing is paid twice."""
import unittest
from datetime import timedelta

from app.models import Deal, Listing, Meeting, Notification, Payment
from app.models.payment import PaymentError
from app.models.utils.clock import nepal_now
from tests.live import LiveCase


class PaymentTest(LiveCase):
    def setUp(self):
        super().setUp()
        for table in ("payments", "deals", "meetings", "notifications"):
            self.db.execute(f"DELETE FROM {table}")
        self.db.execute("UPDATE listings SET status = 'active' WHERE status IN ('sold', 'under_offer')")
        self.db.execute("UPDATE consultant_profiles SET rate = 5000")
        self.buyer, self.seller, self.priya = self.person("buyer"), self.person("sarah"), self.person("consultant")
        self.deal = Deal.make_offer(Listing.find_by_id(3), self.buyer.id, 2_000_000)

    def agree(self):
        for user, stage in ((self.seller, "negotiation"), (self.buyer, "diligence"), (self.buyer, "agreement")):
            Deal.find_for(self.deal.id, user.id).move(user.id, stage)
        return f"/payments/deal/{self.deal.id}"

    def meet(self, answer="yes", minutes=90):
        meeting = Meeting.plan(self.buyer.id, "Advice", "", "", nepal_now() + timedelta(days=1), minutes, 0, {self.priya.id})
        meeting.answer_as(self.priya.id, answer)
        return meeting

    def test_the_advance_of_a_deal(self):
        page = self.agree()
        browser = self.browser("buyer")
        self.assertIn("Pay the advance", browser.get(f"/deals/{self.deal.id}"))
        self.assertIn("Rs 2,00,000", browser.get(page))
        checkout = browser.post(page, method="esewa", amount="1")
        self.assertIn("Test payment", browser.get(checkout))
        receipt = browser.post(checkout, result="paid")
        self.assertIn("Payment complete", browser.get(receipt))
        payment = Payment.for_user(self.buyer.id)[0]
        self.assertEqual((float(payment.amount), payment.status), (200_000, "paid"), "the form cannot change the amount")
        self.assertEqual(Notification.for_user(self.seller.id)[0].message, "You received a test payment")
        self.assertIn("Payment complete", self.browser("sarah").get(receipt))
        self.assertEqual(browser.post(page, method="esewa"), receipt, "already paid")

    def test_only_when_there_is_something_to_pay(self):
        self.browser("buyer").get(f"/payments/deal/{self.deal.id}", 404)
        page = self.agree()
        self.browser("sarah").get(page, 404)
        self.browser("seller").get(page, 404)
        self.browser().get(page, 302)

    def test_a_failed_payment_can_be_tried_again(self):
        page, browser = self.agree(), self.browser("buyer")
        receipt = browser.post(browser.post(page, method="khalti"), result="failed")
        self.assertIn("did not go through", browser.get(receipt))
        self.browser("sarah").get(receipt, 404)
        browser.post(f"{receipt}/checkout", result="paid")
        self.assertEqual(Payment.for_user(self.buyer.id)[0].status, "failed", "a finished payment stays as it is")
        browser.post(browser.post(page, method="khalti"), result="paid")
        self.assertEqual([p.status for p in Payment.for_user(self.buyer.id)], ["paid", "failed"])

    def test_nobody_pays_twice(self):
        self.agree()
        bill = Payment.deal_bill(Deal.find_for(self.deal.id, self.buyer.id))
        first = Payment.find_for(Payment.start(bill, "esewa"), self.buyer.id)
        self.assertEqual(Payment.start(bill, "khalti"), first.id, "goes on with the open one")
        first.finish(True)
        with self.assertRaises(PaymentError):
            first.finish(True)
        with self.assertRaises(PaymentError):
            Payment.start(bill, "esewa")

    def test_a_bill_that_changed_is_not_paid(self):
        page, browser = self.agree(), self.browser("buyer")
        checkout = browser.post(page, method="esewa")
        Deal.find_for(self.deal.id, self.buyer.id).move(self.buyer.id, "withdrawn")
        browser.post(checkout, result="paid")
        self.assertEqual(Payment.for_user(self.buyer.id)[0].status, "failed")

    def test_the_fee_of_a_consultant(self):
        meeting = self.meet()
        browser = self.browser("buyer")
        self.assertIn("Pay the fee", browser.get(f"/meetings/{meeting.id}"))
        page = f"/payments/meeting/{meeting.id}/{self.priya.id}"
        self.assertIn("Rs 7,500", browser.get(page), "an hour and a half at Rs 5,000")
        browser.post(browser.post(page, method="khalti"), result="paid")
        self.assertIn(">Paid<", browser.get(f"/meetings/{meeting.id}"))
        self.assertIn("Advice", self.browser("consultant").get("/payments"))
        self.browser("consultant").get(page, 404)
        self.browser("buyer").get(f"/payments/meeting/{self.meet('waiting').id}/{self.priya.id}", 404)

    def test_wrong_input(self):
        page = self.agree()
        self.assertEqual(self.browser("buyer").post(page, method="cash"), page)
        self.browser("buyer").post(page, 400, token=False, method="esewa")
        self.assertEqual(Payment.for_user(self.buyer.id), [])


if __name__ == "__main__":
    unittest.main()
