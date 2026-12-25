import unittest
from unittest.mock import patch

from app.models.business import Business
from app.models.category import Category


class BusinessTest(unittest.TestCase):

    def setUp(self):
        self.valid_data = {
            "name": "Acme Technologies",
            "category_id": "1",
            "location": "Kathmandu",
            "founded_year": "2020",
        }

    @patch.object(Business, "for_owner", return_value="saved_business")
    @patch.object(Business, "_db")
    def test_save_valid_business(self, mock_db, mock_for_owner):
        mock_db.return_value.execute.return_value = (42, None)

        result = Business.save_for_owner(
            10, self.valid_data, {1}
        )

        self.assertEqual(result, "saved_business")
        mock_db.return_value.execute.assert_called_once_with(
            "INSERT INTO businesses (owner_id, name, category_id, location, founded_year) "
            "VALUES (%s, %s, %s, %s, %s) AS new "
            "ON DUPLICATE KEY UPDATE name = new.name, category_id = new.category_id, "
            "location = new.location, founded_year = new.founded_year",
            (10, "Acme Technologies", 1, "Kathmandu", 2020),
        )
        mock_for_owner.assert_called_once_with(10)

    def test_invalid_business_does_not_write_to_database(self):
        invalid_data = dict(self.valid_data)
        invalid_data["name"] = "A"

        with patch.object(Business, "_db") as mock_db:
            with self.assertRaises(ValueError):
                Business.save_for_owner(10, invalid_data, {1})

        mock_db.assert_not_called()

    def test_invalid_category_does_not_write_to_database(self):
        invalid_data = dict(self.valid_data)
        invalid_data["category_id"] = "999"

        with patch.object(Business, "_db") as mock_db:
            with self.assertRaises(ValueError):
                Business.save_for_owner(10, invalid_data, {1})

        mock_db.assert_not_called()

    @patch.object(Category, "ids", return_value={1})
    @patch.object(Business, "for_owner", return_value=None)
    @patch.object(Business, "_db")
    def test_fetches_category_ids_when_not_provided(
        self, mock_db, mock_for_owner, mock_category_ids
    ):
        Business.save_for_owner(10, self.valid_data)

        mock_category_ids.assert_called_once_with()
        mock_db.return_value.execute.assert_called_once()

    @patch.object(Category, "ids", return_value={1})
    @patch.object(Business, "for_owner", return_value=None)
    @patch.object(Business, "_db")
    def test_uses_supplied_category_ids_without_extra_query(
        self, mock_db, mock_for_owner, mock_category_ids
    ):
        Business.save_for_owner(10, self.valid_data, {1})

        mock_category_ids.assert_not_called()
        mock_db.return_value.execute.assert_called_once()

    def test_business_properties(self):
        business = Business(
            record_id=5,
            owner_id=10,
            name="Acme Technologies",
            category_id=1,
            location="Kathmandu",
            founded_year=2020,
            category_name="Technology",
            default_multiple=4.5,
        )

        self.assertEqual(business.id, 5)
        self.assertEqual(business.owner_id, 10)
        self.assertEqual(business.name, "Acme Technologies")
        self.assertEqual(business.category_id, 1)
        self.assertEqual(business.location, "Kathmandu")
        self.assertEqual(business.founded_year, 2020)
        self.assertEqual(business.category_name, "Technology")
        self.assertEqual(business.default_multiple, 4.5)

    def test_to_dict_returns_expected_business_details(self):
        business = Business(
            record_id=5,
            owner_id=10,
            name="Acme Technologies",
            category_id=1,
            location="Kathmandu",
            founded_year=2020,
            category_name="Technology",
            default_multiple=4.5,
        )

        self.assertEqual(
            business.to_dict(),
            {
                "id": 5,
                "name": "Acme Technologies",
                "category_id": 1,
                "category": "Technology",
                "location": "Kathmandu",
                "founded_year": 2020,
            },
        )

    def test_from_row_converts_database_record(self):
        row = {
            "id": 5,
            "owner_id": 10,
            "name": "Acme Technologies",
            "category_id": 1,
            "location": "Kathmandu",
            "founded_year": 2020,
            "category_name": "Technology",
            "default_multiple": 4.5,
        }

        business = Business.from_row(row)

        self.assertIsInstance(business, Business)
        self.assertEqual(business.id, 5)
        self.assertEqual(business.owner_id, 10)
        self.assertEqual(business.name, "Acme Technologies")
        self.assertEqual(business.category_name, "Technology")
        self.assertEqual(business.default_multiple, 4.5)

    def test_from_row_uses_default_multiple_when_missing(self):
        row = {
            "id": 5,
            "owner_id": 10,
            "name": "Acme Technologies",
            "category_id": 1,
            "location": "Kathmandu",
            "founded_year": 2020,
        }

        business = Business.from_row(row)

        self.assertEqual(business.default_multiple, 3.0)

    @patch.object(Business, "from_row", return_value="converted_business")
    @patch.object(Business, "_db")
    def test_for_owner_returns_converted_business(
        self, mock_db, mock_from_row
    ):
        mock_db.return_value.fetch_one.return_value = {"id": 5}

        result = Business.for_owner(10)

        self.assertEqual(result, "converted_business")
        mock_db.return_value.fetch_one.assert_called_once()
        mock_from_row.assert_called_once_with({"id": 5})

    @patch.object(Business, "_db")
    def test_for_owner_returns_none_when_business_not_found(self, mock_db):
        mock_db.return_value.fetch_one.return_value = None

        result = Business.for_owner(10)

        self.assertIsNone(result)

    @patch.object(Business, "for_owner", return_value="saved_business")
    @patch.object(Business, "_db")
    def test_save_trims_business_name_and_location(
        self, mock_db, mock_for_owner
    ):
        data = {
            "name": "  Acme Technologies  ",
            "category_id": "1",
            "location": "  Kathmandu  ",
            "founded_year": "2020",
        }

        Business.save_for_owner(10, data, {1})

        params = mock_db.return_value.execute.call_args[0][1]

        self.assertEqual(params[1], "Acme Technologies")
        self.assertEqual(params[3], "Kathmandu")

    def test_invalid_location_does_not_write_to_database(self):
        invalid_data = dict(self.valid_data)
        invalid_data["location"] = "A"

        with patch.object(Business, "_db") as mock_db:
            with self.assertRaises(ValueError):
                Business.save_for_owner(10, invalid_data, {1})

        mock_db.assert_not_called()

    def test_invalid_founded_year_does_not_write_to_database(self):
        invalid_data = dict(self.valid_data)
        invalid_data["founded_year"] = "1700"

        with patch.object(Business, "_db") as mock_db:
            with self.assertRaises(ValueError):
                Business.save_for_owner(10, invalid_data, {1})

        mock_db.assert_not_called()

    def test_non_numeric_category_does_not_write_to_database(self):
        invalid_data = dict(self.valid_data)
        invalid_data["category_id"] = "invalid"

        with patch.object(Business, "_db") as mock_db:
            with self.assertRaises(ValueError):
                Business.save_for_owner(10, invalid_data, {1})

        mock_db.assert_not_called()


if __name__ == "__main__":
    unittest.main()
