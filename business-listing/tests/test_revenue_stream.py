
"""Regression tests for revenue stream validation and database operations."""

import unittest
from unittest.mock import Mock, patch

from app.models.revenue_stream import RevenueStream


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

    # ---------- Validation and insertion tests ----------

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

    # ---------- Retrieval tests ----------

    def test_for_business_returns_revenue_stream_objects(self):
        rows = [
            {
                "id": 2,
                "business_id": 10,
                "label": "Online Sales",
                "amount": 250000,
            },
            {
                "id": 1,
                "business_id": 10,
                "label": "Retail Sales",
                "amount": 150000,
            },
        ]
        self.database.fetch_all.return_value = rows

        with patch.object(
            RevenueStream, "_db", return_value=self.database
        ):
            streams = RevenueStream.for_business(10)

        self.assertEqual(len(streams), 2)
        self.assertIsInstance(streams[0], RevenueStream)
        self.assertEqual(streams[0].label, "Online Sales")
        self.assertEqual(streams[0].amount, 250000.0)

    def test_for_business_filters_by_business_id(self):
        self.database.fetch_all.return_value = []

        with patch.object(
            RevenueStream, "_db", return_value=self.database
        ):
            RevenueStream.for_business(10)

        query, params = self.database.fetch_all.call_args.args

        self.assertIn("WHERE business_id = %s", query)
        self.assertIn("ORDER BY amount DESC", query)
        self.assertEqual(params, (10,))

    # ---------- Deletion tests ----------

    def test_remove_returns_true_when_stream_is_deleted(self):
        self.database.execute.return_value = (1, 1)

        with patch.object(
            RevenueStream, "_db", return_value=self.database
        ):
            result = RevenueStream.remove(10, 5)

        self.assertTrue(result)

        query, params = self.database.execute.call_args.args
        self.assertIn("WHERE id = %s AND business_id = %s", query)
        self.assertEqual(params, (5, 10))

    def test_remove_returns_false_when_no_stream_is_deleted(self):
        self.database.execute.return_value = (0, 0)

        with patch.object(
            RevenueStream, "_db", return_value=self.database
        ):
            result = RevenueStream.remove(10, 5)

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
