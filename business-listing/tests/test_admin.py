"""The admin pages and the check that a listing passes before buyers see it."""
import unittest

from app.models import Listing
from tests.live import LiveCase

LISTING = {"title": "Himal Tea House", "category_id": "1", "location": "Namche", "summary": "A busy tea house on the trail.",
           "asking_price": "9000000", "annual_revenue": "5000000", "ebitda": "900000", "employees": "6",
           "year_established": "2015", "status": "active"}


class AdminTest(LiveCase):
    def new_listing(self, **changes):
        address = self.browser("sarah").post("/listings/new", **{**LISTING, **changes})
        return int(address.rsplit("/", 1)[1])

    def test_only_administrators_get_in(self):
        for address in ("/admin", "/admin/users", "/admin/listings"):
            self.browser("admin").get(address)
            self.browser("seller").get(address, 403)
            self.browser().get(address, 302)
        self.browser("seller").post("/admin/listings/1/decide", 403, decision="approve")

    def test_a_listing_is_hidden_until_it_is_approved(self):
        listing_id = self.new_listing(title="Hidden Tea House")
        page = f"/listings/{listing_id}"
        self.browser("buyer").get(page, 404)
        self.browser().get(page, 404)
        self.assertNotIn("Hidden Tea House", self.browser().get("/listings?q=Hidden"))
        self.assertIn("Only you can see", self.browser("sarah").get(page))
        self.assertIn("Hidden Tea House", self.browser("admin").get("/admin/listings"))
        self.browser("admin").post(f"/admin/listings/{listing_id}/decide", decision="approve")
        self.assertIn("Verified", self.browser("buyer").get(page))
        self.assertIn("Hidden Tea House", self.browser().get("/listings?q=Hidden"))

    def test_a_rejection_needs_a_reason_and_the_seller_sees_it(self):
        listing_id = self.new_listing()
        decide = f"/admin/listings/{listing_id}/decide"
        self.browser("admin").post(decide, decision="reject", reason="no")
        self.assertEqual(Listing.find_by_id(listing_id).verification, "pending")
        self.browser("admin").post(decide, decision="reject", reason="The revenue has no proof.")
        self.assertIn("The revenue has no proof.", self.browser("sarah").get(f"/listings/{listing_id}"))
        self.browser("sarah").post(f"/listings/{listing_id}/edit", **{**LISTING, "annual_revenue": "4000000"})
        self.assertEqual(Listing.find_by_id(listing_id).verification, "pending")

    def test_only_new_facts_need_a_new_check(self):
        listing_id = self.new_listing()
        self.browser("admin").post(f"/admin/listings/{listing_id}/decide", decision="approve")
        edit = f"/listings/{listing_id}/edit"
        self.browser("sarah").post(edit, **{**LISTING, "status": "under_offer"})
        self.assertEqual(Listing.find_by_id(listing_id).verification, "approved")
        self.browser("sarah").post(edit, **{**LISTING, "asking_price": "1"})
        self.assertEqual(Listing.find_by_id(listing_id).verification, "pending")

    def test_a_draft_is_not_in_the_queue(self):
        listing_id = self.new_listing(title="Unfinished", status="draft")
        self.assertNotIn("Unfinished", self.browser("admin").get("/admin/listings"))
        self.browser("admin").post(f"/admin/listings/{listing_id}/decide", 404, decision="approve")

    def test_a_suspended_person_is_signed_out_and_hidden(self):
        browser = self.browser("sarah")
        browser.get("/profile")
        address = f"/admin/users/{self.person('sarah').id}/active"
        self.browser("admin").post(address, active="0")
        try:
            browser.get("/profile", 302)
            self.assertNotIn("Riverside Bistro", self.browser().get("/listings?q=Riverside"))
        finally:
            self.browser("admin").post(address, active="1")
        self.assertIn("Riverside Bistro", self.browser().get("/listings?q=Riverside"))

    def test_administrators_cannot_be_suspended_or_changed(self):
        admin = self.person("admin")
        self.browser("admin").post(f"/admin/users/{admin.id}/active", 403, active="0")
        self.browser("admin").post("/profile/update", 200, full_name="Asha Gurung", role="buyer")
        self.assertTrue(self.person("admin").is_admin)

    def test_nobody_can_choose_to_be_an_administrator(self):
        form = {"full_name": "New Person", "email": "new@example.com", "password": "Letters-1", "confirm_password": "Letters-1"}
        self.browser().post("/register", 400, role="admin", **form)
        self.browser("buyer").post("/profile/update", 400, full_name="Michael Ross", role="admin")

    def test_search_finds_people(self):
        page = self.browser("admin").get("/admin/users?q=priya")
        self.assertIn("priya@bizznalatics.com", page)
        self.assertNotIn("michael@bizznalatics.com", page)


if __name__ == "__main__":
    unittest.main()
