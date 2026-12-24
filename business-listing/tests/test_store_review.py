
"""Regression tests for store review model validation."""

import unittest
from datetime import date, timedelta
from unittest.mock import Mock, patch

from models.store_review import StoreReview


class StoreReviewTest(unittest.TestCase):

    def setUp(self):
        self.database = Mock()
        self.valid_data = {
            "rating": "5",
            "comment": "Excellent service and great experience.",
            "reviewed_on": date.today().isoformat(),
        }

    def assert_invalid_without_database_write(self, data):
        with patch.object(StoreReview, "_db") as get_db:
            with self.assertRaises(ValueError):
                StoreReview.add(10, data)

        get_db.assert_not_called()

    def test_add_rejects_missing_rating(self):
        data = {**self.valid_data}
        del data["rating"]
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_rating_below_one(self):
        data = {**self.valid_data, "rating": "0"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_rating_above_five(self):
        data = {**self.valid_data, "rating": "6"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_fractional_rating(self):
        data = {**self.valid_data, "rating": "4.5"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_non_numeric_rating(self):
        data = {**self.valid_data, "rating": "excellent"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_invalid_review_date(self):
        data = {**self.valid_data, "reviewed_on": "not-a-date"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_future_review_date(self):
        future_date = (date.today() + timedelta(days=1)).isoformat()
        data = {**self.valid_data, "reviewed_on": future_date}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_comment_over_300_characters(self):
        data = {**self.valid_data, "comment": "A" * 301}
        self.assert_invalid_without_database_write(data)

    def test_add_accepts_empty_comment(self):
        data = {**self.valid_data, "comment": ""}

        with patch.object(StoreReview, "_db", return_value=self.database):
            StoreReview.add(10, data)

        self.database.execute.assert_called_once_with(
            "INSERT INTO store_reviews "
            "(business_id, rating, comment, reviewed_on) "
            "VALUES (%s, %s, %s, %s)",
            (10, 5, None, data["reviewed_on"]),
        )

    def test_add_saves_valid_review(self):
        with patch.object(StoreReview, "_db", return_value=self.database):
            StoreReview.add(10, self.valid_data)

        self.database.execute.assert_called_once_with(
            "INSERT INTO store_reviews "
            "(business_id, rating, comment, reviewed_on) "
            "VALUES (%s, %s, %s, %s)",
            (
                10,
                5,
                "Excellent service and great experience.",
                self.valid_data["reviewed_on"],
            ),
        )


if __name__ == "__main__":
    unittest.main()
