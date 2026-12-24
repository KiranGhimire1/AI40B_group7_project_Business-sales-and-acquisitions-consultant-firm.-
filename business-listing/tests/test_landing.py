"""Tests for the landing page. They do not need MySQL.

Run from the business-listing folder:  python -m unittest
"""
import unittest
from pathlib import Path

from app import create_app
from app.models.services.landing_content import LandingContent, PaymentMethod, Plan

STATIC = Path(__file__).resolve().parent.parent / "app" / "static"


class LandingContentTest(unittest.TestCase):
    def setUp(self):
        self.content = LandingContent("no-such-folder", {"starter": 1500})

    def test_price_label(self):
        starter, growth, _ = self.content.plans
        self.assertEqual(starter.price_label, "Rs 1,500 a month")
        self.assertEqual(growth.price_label, "Price at launch")

    def test_plan_is_read_only(self):
        with self.assertRaises(AttributeError):
            Plan("a", "A", "", ()).name = "B"

    def test_payment_method_is_abstract(self):
        with self.assertRaises(TypeError):
            PaymentMethod("x", "X")

    def test_every_payment_method_explains_itself(self):
        for method in self.content.payment_methods:
            self.assertTrue(method.instructions())

    def test_payment_logos_exist(self):
        logos = [method.logo for method in self.content.payment_methods if method.logo]
        self.assertEqual(len(logos), 3)
        for logo in logos:
            self.assertTrue((STATIC / logo).is_file(), logo)

    def test_bank_transfer_uses_an_icon(self):
        bank = [m for m in self.content.payment_methods if m.key == "bank"][0]
        self.assertIsNone(bank.logo)
        self.assertEqual(bank.icon, "bank")

    def test_missing_photos_are_left_out(self):
        self.assertEqual(self.content.photos, {})


class LandingPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = create_app().test_client().get("/").get_data(as_text=True)

    def test_shows_plans_payments_and_listings(self):
        for text in ("Growth", "Fonepay QR", "Rs 1,85,00,000", "Price at launch"):
            self.assertIn(text, self.html)

    def test_sample_dashboard_has_every_measure(self):
        for measure in ("sales", "profit", "ads", "emails"):
            self.assertIn(f'data-m="{measure}"', self.html)

    def test_scenery_is_on_the_page_and_exists(self):
        for name in ("peak", "valley", "river", "movement", "elephant", "elephant-steps",
                     "peak-small", "valley-small", "river-small", "elephant-small"):
            picture = f"images/scene/{name}.webp"
            self.assertIn(f'data-{name}="/static/{picture}?v=', self.html)
            self.assertTrue((STATIC / picture).is_file(), picture)

    def test_weak_computers_download_less(self):
        def size(name):
            return (STATIC / "images" / "scene" / f"{name}.webp").stat().st_size
        for name in ("peak", "valley", "river", "elephant"):
            self.assertLess(size(f"{name}-small"), size(name), name)

    def test_browser_keeps_files_until_they_change(self):
        client = create_app().test_client()
        for address, seconds in (("/static/JS/power.js?v=1", 31536000), ("/static/JS/power.js", 3600)):
            with client.get(address) as reply:
                self.assertIn(f"max-age={seconds}", reply.headers["Cache-Control"])
        self.assertIn("no-store", client.get("/").headers["Cache-Control"])
        self.assertIn("/static/JS/power.js?v=", self.html)

    def test_customer_cards_have_photos(self):
        for name in ("shop", "restaurant", "factory"):
            self.assertIn(f"images/landing/{name}.webp", self.html)

    def test_page_ends_with_the_elephant(self):
        self.assertIn("Follow every", self.html)
        self.assertIn('class="walker"', self.html)

    def test_english_page_has_no_nepali_letters(self):
        self.assertFalse([c for c in self.html if "\u0900" <= c <= "\u097f"])


if __name__ == "__main__":
    unittest.main()
