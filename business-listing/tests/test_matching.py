"""Buyer matching: the score, its reasons, and both sides of the page."""
import unittest
from types import SimpleNamespace

from app.models import BuyerPreference, Notification
from app.models.services import BuyerMatcher
from tests.live import LiveCase

EMPTY = {"category_ids": "", "locations": "", "min_price": None, "max_price": None, "min_revenue": None, "min_ebitda": None}


def wish(**changes):
    return BuyerPreference({"id": 1, **EMPTY, **changes})


def listing(**changes):
    return SimpleNamespace(**{"category_id": 2, "category_name": "Software", "location": "Lalitpur", "asking_price": 1000000,
                              "annual_revenue": 500000, "ebitda": 100000, **changes})


class ScoreTest(unittest.TestCase):
    def test_only_what_the_buyer_filled_in_counts(self):
        self.assertIsNone(BuyerMatcher.score(wish(), listing()))
        self.assertEqual(BuyerMatcher.score(wish(category_ids="2"), listing())["score"], 100)
        half = BuyerMatcher.score(wish(category_ids="2", max_price=500000), listing())
        self.assertEqual(half["score"], 50)
        self.assertEqual([reason["status"] for reason in half["reasons"]], ["match", "miss"])

    def test_a_little_over_the_budget_is_half_as_good(self):
        self.assertEqual(BuyerMatcher.score(wish(max_price=900000), listing())["score"], 50)
        self.assertEqual(BuyerMatcher.score(wish(max_price=800000), listing())["score"], 0)

    def test_places_and_minimums(self):
        good = wish(locations="Pokhara, lalitpur", min_revenue=400000, min_ebitda=100000)
        self.assertEqual(BuyerMatcher.score(good, listing())["score"], 100)
        self.assertEqual(BuyerMatcher.score(wish(min_ebitda=100001), listing())["score"], 0)

    def test_the_best_come_first_and_poor_ones_are_left_out(self):
        good, poor, better = listing(location="Butwal"), listing(category_id=9, location="Butwal"), listing()
        found = BuyerMatcher.listings_for(wish(category_ids="2", locations="Lalitpur"), [good, poor, better])
        self.assertEqual([item for item, _ in found], [better, good])


class MatchPageTest(LiveCase):
    def test_a_buyer_saves_wishes_and_sees_matches(self):
        browser = self.browser("consultant")
        browser.post("/matches", categories=["1"], locations="Pokhara", max_price="200000000")
        page = browser.get("/matches")
        self.assertIn("Riverside Bistro", page)
        self.assertIn("100%", page)
        browser.post("/matches", categories=[], locations="", max_price="")
        self.assertNotIn("Businesses for you", browser.get("/matches"))

    def test_wrong_input(self):
        browser = self.browser("consultant")
        self.assertIn("must be above", browser.post("/matches", 400, min_price="10", max_price="5"))
        browser.post("/matches", 400, min_price="many")
        browser.post("/matches", 400, token=False)
        self.browser().post("/matches", 302)

    def test_a_seller_sees_buyers(self):
        page = self.browser("sarah").get("/matches")
        self.assertIn("Buyers for your listings", page)
        self.assertIn("Michael Ross", page)

    def test_an_approved_listing_is_announced_to_buyers_who_want_it(self):
        buyer = self.person("buyer")
        before = Notification.unread_count(buyer.id)
        self.browser("admin").post("/admin/listings/2/decide", decision="approve")
        self.assertEqual(Notification.unread_count(buyer.id), before + 1)


if __name__ == "__main__":
    unittest.main()
