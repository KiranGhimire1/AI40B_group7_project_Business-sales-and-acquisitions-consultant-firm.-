"""The bell: who is told what, and that nobody can read somebody else's."""
import unittest

from app.models import Notification
from tests.live import LiveCase


class NotificationTest(LiveCase):
    def setUp(self):
        super().setUp()
        self.db.execute("DELETE FROM notifications")
        self.buyer = self.person("buyer")

    def test_the_bell_counts_and_opening_marks_as_read(self):
        browser = self.browser("buyer")
        self.assertIn("Nothing new", browser.get("/notifications"))
        Notification.send(self.buyer.id, "deal", "Your offer was accepted", "/watchlist", "CloudLedger")
        self.assertIn('<em class="badge">1</em>', browser.get("/notifications"))
        note = Notification.for_user(self.buyer.id)[0]
        self.assertEqual(browser.client.get(f"/notifications/{note.id}").headers["Location"], "/watchlist")
        self.assertEqual(Notification.unread_count(self.buyer.id), 0)

    def test_others_cannot_open_it(self):
        Notification.send(self.buyer.id, "deal", "Your offer was accepted", "/watchlist")
        note = Notification.for_user(self.buyer.id)[0]
        self.browser("seller").get(f"/notifications/{note.id}", 404)
        self.browser().get(f"/notifications/{note.id}", 302)
        self.browser("seller").post("/notifications/read")
        self.assertEqual(Notification.unread_count(self.buyer.id), 1)

    def test_mark_all_needs_the_security_token(self):
        Notification.send(self.buyer.id, "deal", "Your offer was accepted", "/watchlist")
        self.browser("buyer").post("/notifications/read", 400, token=False)
        self.browser("buyer").post("/notifications/read")
        self.assertEqual(Notification.unread_count(self.buyer.id), 0)

    def test_administrators_hear_about_a_listing_that_waits(self):
        form = {"title": "Tea House", "category_id": "1", "location": "Ilam", "summary": "A tea house with a loyal crowd of regulars.",
                "description": "", "asking_price": "9000000", "annual_revenue": "6000000", "ebitda": "1500000",
                "employees": "4", "year_established": "2012", "status": "active"}
        admin = self.person("admin")
        page = self.browser("seller").post("/listings/new", **form)
        self.assertEqual([note.message for note in Notification.for_user(admin.id)], ["A listing waits for your check"])
        number = page.rsplit("/", 1)[1]
        self.browser("seller").post(f"/listings/{number}/edit", **{**form, "asking_price": "9500000"})
        self.assertEqual(Notification.unread_count(admin.id), 1, "told once while it waits")
        self.browser("seller").post(f"/listings/{number}/delete")

    def test_the_seller_hears_about_a_decision(self):
        self.browser("admin").post("/admin/listings/1/decide", decision="approve")
        page = self.browser("sarah").get("/notifications")
        self.assertIn("Your listing is approved", page)
        self.assertIn("Riverside Bistro", page)


if __name__ == "__main__":
    unittest.main()
