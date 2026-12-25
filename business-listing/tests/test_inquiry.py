import unittest
from unittest.mock import Mock, patch

from app.models.inquiry import Inquiry


class InquiryTest(unittest.TestCase):

    def test_create_saves_valid_message_and_returns_id(self):
        db = Mock()
        db.execute.return_value = (42, None)

        with patch.object(Inquiry, "_db", return_value=db):
            result = Inquiry.create(
                10,
                20,
                "  I am interested in this business listing.  "
            )

        self.assertEqual(result, 42)
        db.execute.assert_called_once_with(
            "INSERT INTO inquiries (listing_id, sender_id, message) VALUES (%s, %s, %s)",
            (10, 20, "I am interested in this business listing."),
        )

    def test_create_rejects_message_that_is_too_short(self):
        self._assert_invalid_message("Short")

    def test_create_rejects_message_that_is_too_long(self):
        self._assert_invalid_message("A" * 1001)

    def test_create_rejects_empty_message(self):
        self._assert_invalid_message("   ")

    def _assert_invalid_message(self, message):
        with patch.object(Inquiry, "_db") as get_db:
            with self.assertRaises(ValueError):
                Inquiry.create(10, 20, message)

        get_db.assert_not_called()


if __name__ == "__main__":
    unittest.main()