
import unittest
from unittest.mock import Mock, patch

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


if __name__ == "__main__":
    unittest.main()
