"""Tests for showing and reading rupee amounts. They do not need MySQL."""
import unittest

from app.models.utils.formatting import Money
from app.models.utils.validators import Validator


class MoneyTest(unittest.TestCase):
    def test_full_uses_lakh_and_crore_commas(self):
        cases = {0: "Rs 0", 999: "Rs 999", 1500: "Rs 1,500", 100000: "Rs 1,00,000",
                 4260000: "Rs 42,60,000", 18500000: "Rs 1,85,00,000", -2500: "-Rs 2,500", None: "-"}
        for value, expected in cases.items():
            self.assertEqual(Money.full(value), expected)

    def test_short_uses_lakh_and_crore(self):
        cases = {99999: "Rs 99,999", 100000: "Rs 1 L", 4260000: "Rs 42.6 L", 9999999: "Rs 1 Cr",
                 10000000: "Rs 1 Cr", 161000000: "Rs 16.1 Cr", -4260000: "-Rs 42.6 L", None: "-"}
        for value, expected in cases.items():
            self.assertEqual(Money.short(value), expected)

    def test_forms_accept_rupee_amounts(self):
        for typed in ("Rs 42,60,000", "4260000", "42,60,000"):
            self.assertEqual(Validator.revenue_stream({"label": "Sales", "amount": typed}), {})
            self.assertEqual(Validator.to_number(typed), 4260000)

    def test_whole_number_conversion_accepts_integers(self):
            self.assertEqual(Validator.to_number("2", whole=True), 2)
            self.assertEqual(Validator.to_number("0", whole=True), 0)
            self.assertEqual(Validator.to_number("42,600", whole=True), 42600)
            self.assertIsNone(Validator.to_number("", whole=True))

    def test_whole_number_conversion_rejects_decimals(self):
        for value in ("2.9", "-2.9", "2.0", "abc"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Validator.to_number(value, whole=True)

if __name__ == "__main__":
    unittest.main()
