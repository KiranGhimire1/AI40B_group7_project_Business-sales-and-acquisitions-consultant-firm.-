
"""Regression tests for revenue stream validation."""

import unittest
from unittest.mock import Mock, patch

from models.revenue_stream import RevenueStream


class RevenueStreamTest(unittest.TestCase):

    def setUp(self):
        self.database = Mock()
        self.valid_data = {
            "label": "Online Sales",
            "amount": "250000",
        }

    def assert_invalid_without_database_write(self, data):
        with patch.object(RevenueStream, "_db") as get_db:
            with self.assertRaises(ValueError):
                RevenueStream.add(10, data)

        get_db.assert_not_called()

    def test_add_rejects_missing_label(self):
        self.assert_invalid_without_database_write({
            **self.valid_data, "label": ""
        })

    def test_add_rejects_short_label(self):
        self.assert_invalid_without_database_write({
            **self.valid_data, "label": "A"
        })

    def test_add_rejects_long_label(self):
        self.assert_invalid_without_database_write({
            **self.valid_data, "label": "A" * 61
        })

    def test_add_rejects_zero_amount(self):
        self.assert_invalid_without_database_write({
            **self.valid_data, "amount": "0"
        })

    def test_add_rejects_negative_amount(self):
        self.assert_invalid_without_database_write({
            **self.valid_data, "amount": "-100"
        })

    def test_add_rejects_non_numeric_amount(self):
        self.assert_invalid_without_database_write({
            **self.valid_data, "amount": "invalid"
        })

    def test_add_saves_valid_data(self):
        with patch.object(
            RevenueStream, "_db", return_value=self.database
        ):
            RevenueStream.add(10, self.valid_data)

        self.database.execute.assert_called_once_with(
            "INSERT INTO revenue_streams (business_id, label, amount) "
            "VALUES (%s, %s, %s)",
            (10, "Online Sales", 250000.0),
        )


if __name__ == "__main__":
    unittest.main()
