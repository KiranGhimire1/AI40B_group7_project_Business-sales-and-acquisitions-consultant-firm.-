"""Deals: from the offer to the sale, and who may do what."""
import unittest

from app.models import Deal, Listing, Notification
from tests.live import LiveCase

LISTING = 3  # Trailhead Outfitters, sold by Sarah


class DealTest(LiveCase):
    def setUp(self):
        super().setUp()
        self.db.execute("DELETE FROM deals")
        self.db.execute("DELETE FROM notifications")
        self.db.execute("UPDATE listings SET status = 'active', verification = 'approved' WHERE id = %s", (LISTING,))
        self.buyer, self.seller = self.person("buyer"), self.person("sarah")

    def offer(self, who="buyer", expect=200, **form):
        self.browser(who).post(f"/listings/{LISTING}/offer", expect, **{"offer": "90000000", "note": "Cash", **form})
        return Deal.open_for(LISTING, self.person(who).id)

    def move(self, who, deal, stage):
        self.browser(who).post(f"/deals/{deal.id}/move", stage=stage)
        return Deal.find_for(deal.id, self.buyer.id).stage

    def test_the_whole_way_to_a_sale(self):
        deal = self.offer()
        self.assertIn("Trailhead Outfitters", self.browser("sarah").get("/deals"))
        self.assertEqual(Notification.for_user(self.seller.id)[0].message, Deal.NEWS["offer"])
        self.assertEqual(self.move("sarah", deal, "negotiation"), "negotiation")
        self.assertEqual(Listing.find_by_id(LISTING).status, "under_offer")
        self.assertEqual(self.move("buyer", deal, "diligence"), "diligence")
        self.assertEqual(self.move("buyer", deal, "agreement"), "agreement")
        self.assertEqual(self.move("sarah", deal, "closed"), "closed")
        self.assertEqual(Listing.find_by_id(LISTING).status, "sold")
        self.assertIn("Closed", self.browser("buyer").get(f"/deals/{deal.id}"))
        self.assertEqual(len(Deal.find_for(deal.id, self.buyer.id).events()), 5)

    def test_steps_cannot_be_skipped_or_done_by_the_wrong_side(self):
        deal = self.offer()
        self.assertEqual(self.move("buyer", deal, "negotiation"), "offer")
        self.assertEqual(self.move("sarah", deal, "closed"), "offer")
        self.assertEqual(self.move("sarah", deal, "withdrawn"), "offer")
        self.assertEqual(self.move("sarah", deal, "nonsense"), "offer")
        self.move("sarah", deal, "negotiation")
        self.move("sarah", deal, "diligence")
        self.move("sarah", deal, "agreement")
        self.assertEqual(self.move("buyer", deal, "closed"), "agreement")

    def test_a_sale_ends_the_other_offers(self):
        deal, other = self.offer(), self.offer("consultant")
        for stage in ("negotiation", "diligence", "agreement", "closed"):
            self.move("sarah", deal, stage)
        self.assertEqual(Deal.find_for(other.id, self.seller.id).stage, "declined")
        self.assertEqual(Notification.for_user(other.buyer_id)[0].message, Deal.NEWS["declined"])

    def test_the_listing_opens_again_when_a_deal_ends(self):
        deal = self.offer()
        self.move("sarah", deal, "negotiation")
        self.move("buyer", deal, "withdrawn")
        self.assertEqual(Listing.find_by_id(LISTING).status, "active")
        self.assertIsNotNone(self.offer(), "a new offer is possible after the first one ended")

    def test_only_the_buyer_changes_the_price_and_only_early(self):
        deal = self.offer()
        page = f"/deals/{deal.id}/offer"
        self.browser("sarah").post(page, 400, offer="1")
        self.browser("buyer").post(page, 200, offer="95000000")
        self.assertEqual(float(Deal.find_for(deal.id, self.buyer.id).offer), 95000000)
        self.move("sarah", deal, "negotiation")
        self.move("sarah", deal, "diligence")
        self.browser("buyer").post(page, 400, offer="1")

    def test_offers_that_are_refused(self):
        self.offer(expect=400, offer="0")
        self.offer(expect=400, offer="lots")
        self.offer(expect=400, note="x" * 501)
        self.offer("sarah", expect=400)
        self.offer()
        self.offer(expect=400)
        self.browser().post(f"/listings/{LISTING}/offer", 302, offer="5")
        self.browser("buyer").post("/listings/13/offer", 404, offer="5")
        self.browser("buyer").post(f"/listings/{LISTING}/offer", 400, token=False, offer="5")

    def test_others_cannot_see_a_deal(self):
        deal = self.offer()
        for who in ("consultant", "seller", "admin"):
            self.browser(who).get(f"/deals/{deal.id}", 404)
            self.browser(who).post(f"/deals/{deal.id}/move", 404, stage="declined")


if __name__ == "__main__":
    unittest.main()
