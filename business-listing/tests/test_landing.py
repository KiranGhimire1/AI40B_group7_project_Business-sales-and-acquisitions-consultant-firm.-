"""Tests for the landing page. They do not need MySQL.

Run from the business-listing folder:  python -m unittest
"""
import unittest

from app import create_app
from services.landing_content import LandingContent, PaymentMethod, Plan
from utils.formatting import Rupees


class RupeesTest(unittest.TestCase):
    def test_uses_lakh_and_crore_commas(self):
        cases = {0: "Rs 0", 999: "Rs 999", 1500: "Rs 1,500", 100000: "Rs 1,00,000",
                 4260000: "Rs 42,60,000", 18500000: "Rs 1,85,00,000", -2500: "-Rs 2,500"}
        for value, expected in cases.items():
            self.assertEqual(Rupees.full(value), expected)

    def test_missing_value(self):
        self.assertEqual(Rupees.full(None), "-")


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

    def test_missing_photos_are_left_out(self):
        self.assertEqual(self.content.photos, {})


class LandingPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = create_app().test_client().get("/").get_data(as_text=True)

    def test_shows_plans_payments_and_listings(self):
        for text in ("Growth", "Fonepay QR", "Rs 1,85,00,000", "Price at launch"):
            self.assertIn(text, self.html)

    def test_english_page_has_no_nepali_letters(self):
        self.assertFalse([c for c in self.html if "\u0900" <= c <= "\u097f"])


if __name__ == "__main__":
    unittest.main()
