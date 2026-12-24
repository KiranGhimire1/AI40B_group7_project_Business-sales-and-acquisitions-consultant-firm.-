
"""Regression tests for contact message model validation."""

import unittest
from unittest.mock import Mock, patch

from models.contact_message import ContactMessage


class ContactMessageTest(unittest.TestCase):

    def setUp(self):
        self.database = Mock()
        self.valid_data = {
            "name": "Kiran Ghimire",
            "email": "Kiran@example.com",
            "message": "I would like to know more about your services.",
        }

    def assert_invalid_without_database_write(self, data):
        with patch.object(ContactMessage, "_db") as get_db:
            with self.assertRaises(ValueError):
                ContactMessage.create(
                    data.get("name", ""),
                    data.get("email", ""),
                    data.get("message", ""),
                )

        get_db.assert_not_called()

    def test_create_rejects_short_name(self):
        data = {**self.valid_data, "name": "A"}
        self.assert_invalid_without_database_write(data)

    def test_create_rejects_long_name(self):
        data = {**self.valid_data, "name": "A" * 81}
        self.assert_invalid_without_database_write(data)

    def test_create_rejects_invalid_email(self):
        data = {**self.valid_data, "email": "invalid-email"}
        self.assert_invalid_without_database_write(data)

    def test_create_rejects_missing_email(self):
        data = {**self.valid_data, "email": ""}
        self.assert_invalid_without_database_write(data)

    def test_create_rejects_email_over_120_characters(self):
        data = {
            **self.valid_data,
            "email": "a" * 110 + "@example.com",
        }
        self.assert_invalid_without_database_write(data)

    def test_create_rejects_short_message(self):
        data = {**self.valid_data, "message": "Short"}
        self.assert_invalid_without_database_write(data)

    def test_create_rejects_long_message(self):
        data = {**self.valid_data, "message": "A" * 1001}
        self.assert_invalid_without_database_write(data)

    def test_create_rejects_empty_message(self):
        data = {**self.valid_data, "message": ""}
        self.assert_invalid_without_database_write(data)

    def test_create_saves_valid_message_and_returns_id(self):
        self.database.execute.return_value = (25, None)

        with patch.object(ContactMessage, "_db", return_value=self.database):
            result = ContactMessage.create(
                self.valid_data["name"],
                self.valid_data["email"],
                self.valid_data["message"],
            )

        self.assertEqual(result, 25)
        self.database.execute.assert_called_once_with(
            "INSERT INTO contact_messages (name, email, message) "
            "VALUES (%s, %s, %s)",
            (
                "Kiran Ghimire",
                "kiran@example.com",
                "I would like to know more about your services.",
            ),
        )


if __name__ == "__main__":
    unittest.main()
