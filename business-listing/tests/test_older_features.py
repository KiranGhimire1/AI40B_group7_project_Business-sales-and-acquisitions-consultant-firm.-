"""The features the app had first, used from start to end in a real database."""
from app.models import Business, ContactMessage, Listing, User
from tests.live import LiveCase

EMAIL, PASSWORD = "sita@example.com", "Summit#2082x"


class AccountTest(LiveCase):
    def test_register_sign_in_change_profile_and_sign_out(self):
        browser = self.browser()
        self.assertIn("/login", browser.post("/register", full_name="Sita Rai", email=EMAIL, role="buyer",
                                             password=PASSWORD, confirm_password=PASSWORD))
        browser.post("/register", expect=400, full_name="Sita Rai", email=EMAIL, role="buyer",
                     password=PASSWORD, confirm_password=PASSWORD)  # the email is taken
        browser.post("/login", expect=401, email=EMAIL, password="wrong")
        self.assertIn("/dashboard", browser.post("/login", email=EMAIL, password=PASSWORD))
        browser.post("/profile/update", expect=200, full_name="Sita Gurung", role="seller",
                     company="Rai Tea", job_title="Owner", phone="", bio="")
        user = User.find_by_email(EMAIL)
        self.assertEqual((user.full_name, user.role, user.company), ("Sita Gurung", "seller", "Rai Tea"))
        self.assertIn("Sita Gurung", browser.get("/profile"))
        browser.get("/dashboard")  # without a business yet
        self.assertIn("/login", browser.post("/logout"))
        browser.get("/dashboard", status=302)

    def test_contact_form_reaches_the_team(self):
        self.browser().post("/contact", expect=200, name="Hari", email="hari@example.com",
                            message="How do I sell my tea shop?")
        self.assertEqual(ContactMessage.latest(1)[0].message, "How do I sell my tea shop?")
        self.assertIn("How do I sell my tea shop?", self.browser("admin").get("/admin"))


class MarketTest(LiveCase):
    def search(self, words):
        reply = self.app.test_client().get("/api/listings", query_string=words)
        self.assertEqual(reply.status_code, 200)
        return reply.get_json()

    def test_browse_and_search(self):
        found = self.search({})
        self.assertGreater(found["total"], 1)
        title = Listing.search(per_page=1)[0][0].title
        self.assertIn(title, self.browser().get("/listings"))
        one = self.search({"q": title})
        self.assertIn(title, one["html"])
        self.assertLess(one["total"], found["total"])
        self.assertEqual(self.search({"q": "zzzz nothing"})["total"], 0)
        self.assertEqual(self.search({"min_price": "999999999999"})["total"], 0)

    def test_watchlist_adds_and_removes(self):
        buyer, seller = self.browser("buyer"), self.person("seller")
        listing = next(item for item in Listing.by_seller(seller.id) if item.is_public)
        was_saved = listing.title in buyer.get("/watchlist")
        for saved in (not was_saved, was_saved):
            buyer.post(f"/api/listings/{listing.id}/watch", expect=200)
            self.assertEqual(listing.title in buyer.get("/watchlist"), saved)
        self.assertIn(listing.title, self.browser("seller").get("/my-listings"))


class ValuationTest(LiveCase):
    def test_the_dashboard_shows_the_value_of_the_saved_figures(self):
        seller = self.browser("seller")
        reply = seller.client.get("/api/dashboard").get_json()
        self.assertGreater(reply["data"]["valuation"], 0)
        self.assertEqual(reply["data"]["business"]["name"], Business.for_owner(self.person("seller").id).name)
        page = seller.get("/dashboard")
        for text in ("Valuation", "Sales"):
            self.assertIn(text, page)
