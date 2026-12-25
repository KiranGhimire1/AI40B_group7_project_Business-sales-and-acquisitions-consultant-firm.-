"""Regression tests for advertising expenditure validation."""

import unittest
from datetime import date, timedelta
from unittest.mock import Mock, patch

from app.models.ad_spend import AdSpend


class AdSpendTest(unittest.TestCase):

    def setUp(self):
        self.database = Mock()
        self.valid_data = {
            "platform": "facebook",
            "spent_on": date.today().isoformat(),
            "amount": "25000",
            "clicks": "150",
        }

    def assert_invalid_without_database_write(self, data):
        with patch.object(AdSpend, "_db") as get_db:
            with self.assertRaises(ValueError):
                AdSpend.add(10, data)

        get_db.assert_not_called()

    def test_add_rejects_invalid_platform(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "platform": "instagram",
        })

    def test_add_rejects_missing_platform(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "platform": "",
        })

    def test_add_rejects_invalid_date(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "spent_on": "not-a-date",
        })

    def test_add_rejects_future_date(self):
        future_date = (date.today() + timedelta(days=1)).isoformat()
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "spent_on": future_date,
        })

    def test_add_rejects_zero_amount(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "amount": "0",
        })

    def test_add_rejects_negative_amount(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "amount": "-100",
        })

    def test_add_rejects_non_numeric_amount(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "amount": "invalid",
        })

    def test_add_rejects_negative_clicks(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "clicks": "-5",
        })

    def test_add_rejects_fractional_clicks(self):
        self.assert_invalid_without_database_write({
            **self.valid_data,
            "clicks": "12.5",
        })

    def test_add_saves_valid_data(self):
        with patch.object(AdSpend, "_db", return_value=self.database):
            AdSpend.add(10, self.valid_data)

        self.database.execute.assert_called_once_with(
            "INSERT INTO ad_spend (business_id, platform, spent_on, amount, clicks) VALUES (%s, %s, %s, %s, %s)",
            (
                10,
                "facebook",
                self.valid_data["spent_on"],
                25000.0,
                150,
            ),
        )


if __name__ == "__main__":
    unittest.main()