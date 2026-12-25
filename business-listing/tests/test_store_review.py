
"""Regression tests for store review validation and database operations."""

import unittest
from datetime import date, timedelta
from unittest.mock import Mock, patch

from app.models.store_review import StoreReview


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

    # ---------- Validation and insertion tests ----------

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

    # ---------- Retrieval tests ----------

    def test_between_returns_store_review_objects(self):
        review_date = date.today()
        rows = [
            {
                "id": 1,
                "rating": 5,
                "comment": "Excellent service.",
                "reviewed_on": review_date,
            },
            {
                "id": 2,
                "rating": 4,
                "comment": "Good experience.",
                "reviewed_on": review_date,
            },
        ]
        self.database.fetch_all.return_value = rows

        with patch.object(StoreReview, "_db", return_value=self.database):
            reviews = StoreReview.between(
                10, date(2026, 1, 1), date(2026, 12, 31)
            )

        self.assertEqual(len(reviews), 2)
        self.assertIsInstance(reviews[0], StoreReview)
        self.assertEqual(reviews[0].rating, 5)
        self.assertEqual(reviews[0].comment, "Excellent service.")

    def test_between_filters_by_business_and_date_range(self):
        self.database.fetch_all.return_value = []

        start = date(2026, 1, 1)
        end = date(2026, 12, 31)

        with patch.object(StoreReview, "_db", return_value=self.database):
            StoreReview.between(10, start, end)

        query, params = self.database.fetch_all.call_args.args

        self.assertIn("WHERE business_id = %s", query)
        self.assertIn("reviewed_on BETWEEN %s AND %s", query)
        self.assertIn("ORDER BY reviewed_on DESC, id DESC", query)
        self.assertEqual(params, (10, start, end))

    # ---------- Conversion tests ----------

    def test_from_row_converts_database_values(self):
        review_date = date.today()
        row = {
            "id": 5,
            "rating": "4",
            "comment": None,
            "reviewed_on": review_date,
        }

        review = StoreReview.from_row(row)

        self.assertEqual(review.rating, 4)
        self.assertEqual(review.comment, "")
        self.assertEqual(review.reviewed_on, review_date)

    def test_to_dict_returns_review_details(self):
        review_date = date.today()
        review = StoreReview(
            record_id=5,
            rating=4,
            comment="Good experience.",
            reviewed_on=review_date,
        )

        self.assertEqual(
            review.to_dict(),
            {
                "id": 5,
                "rating": 4,
                "comment": "Good experience.",
                "reviewed_on": review_date.isoformat(),
            },
        )


if __name__ == "__main__":
    unittest.main()
