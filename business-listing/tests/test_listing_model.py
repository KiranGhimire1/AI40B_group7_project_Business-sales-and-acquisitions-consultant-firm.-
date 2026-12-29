
"""Regression tests for listing model validation and database writes."""

import unittest
from datetime import date
from unittest.mock import Mock, patch

from app.models.listing import Listing


class ListingModelTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()
        self.valid_data = {
            "title": "Family Restaurant",
            "category_id": "1",
            "location": "Kathmandu",
            "summary": "Established restaurant with loyal customers.",
            "description": "A profitable local restaurant.",
            "asking_price": "5000000",
            "annual_revenue": "2000000",
            "ebitda": "500000",
            "employees": "8",
            "year_established": "2010",
            "status": "active",
        }

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_invalid_listing_without_database_write(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["asking_price"] = "0"

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_unknown_category(self, get_db, get_category_ids):
        invalid_data = dict(self.valid_data)
        invalid_data["category_id"] = "999"

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_fractional_employee_count(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["employees"] = "2.5"

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_update_rejects_invalid_listing_without_database_write(
        self, get_db, get_category_ids
    ):
        listing = Listing(record_id=20, seller_id=10)
        invalid_data = dict(self.valid_data)
        invalid_data["title"] = ""

        with self.assertRaises(ValueError):
            listing.update(invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "find_by_id")
    @patch.object(Listing, "_db")
    def test_create_saves_valid_listing(
        self, get_db, find_by_id, get_category_ids
    ):
        get_db.return_value = self.database
        self.database.execute.return_value = (42, 1)
        expected_listing = Mock()
        find_by_id.return_value = expected_listing

        result = Listing.create(10, self.valid_data)

        self.database.execute.assert_called_once()
        self.assertIn(
            "INSERT INTO listings",
            self.database.execute.call_args.args[0],
        )
        self.assertIs(result, expected_listing)
        find_by_id.assert_called_once_with(42)

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_update_saves_valid_listing(self, get_db, get_category_ids):
        get_db.return_value = self.database
        listing = Listing(record_id=20, seller_id=10)

        listing.update(self.valid_data)

        saved, checked = self.database.execute.call_args_list
        self.assertIn("UPDATE listings", saved.args[0])
        self.assertIn("verification", checked.args[0], "new facts need a new check")

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_ebitda_above_revenue(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["ebitda"] = "2500000"

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_excessive_ebitda_loss(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["ebitda"] = "-2000000000"

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_employee_count_above_database_limit(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["employees"] = "65536"

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_future_establishment_year(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["year_established"] = str(date.today().year + 1)

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_invalid_status(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["status"] = "pending"

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()

    @patch("app.models.listing.Category.ids", return_value={1, 2, 3})
    @patch.object(Listing, "_db")
    def test_create_rejects_description_over_5000_characters(
        self, get_db, get_category_ids
    ):
        invalid_data = dict(self.valid_data)
        invalid_data["description"] = "A" * 5001

        with self.assertRaises(ValueError):
            Listing.create(10, invalid_data)

        get_db.assert_not_called()


if __name__ == "__main__":
    unittest.main()
