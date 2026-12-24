
"""Regression tests for email campaign model validation."""

import unittest
from datetime import date, timedelta
from unittest.mock import Mock, patch

from models.email_campaign import EmailCampaign


class EmailCampaignTest(unittest.TestCase):

    def setUp(self):
        self.database = Mock()
        self.valid_data = {
            "subject": "December Business Update",
            "sent_on": date.today().isoformat(),
            "sent": "1000",
            "delivered": "950",
            "opened": "700",
            "clicked": "300",
        }

    def assert_invalid_without_database_write(self, data):
        with patch.object(EmailCampaign, "_db") as get_db:
            with self.assertRaises(ValueError):
                EmailCampaign.add(10, data)

        get_db.assert_not_called()

    def test_add_rejects_missing_subject(self):
        data = {**self.valid_data, "subject": ""}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_short_subject(self):
        data = {**self.valid_data, "subject": "A"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_long_subject(self):
        data = {**self.valid_data, "subject": "A" * 121}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_invalid_date(self):
        data = {**self.valid_data, "sent_on": "not-a-date"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_future_date(self):
        future_date = (date.today() + timedelta(days=1)).isoformat()
        data = {**self.valid_data, "sent_on": future_date}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_zero_sent_count(self):
        data = {**self.valid_data, "sent": "0"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_negative_sent_count(self):
        data = {**self.valid_data, "sent": "-10"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_fractional_sent_count(self):
        data = {**self.valid_data, "sent": "100.5"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_delivered_greater_than_sent(self):
        data = {**self.valid_data, "delivered": "1001"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_opened_greater_than_delivered(self):
        data = {**self.valid_data, "opened": "951"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_clicked_greater_than_opened(self):
        data = {**self.valid_data, "clicked": "701"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_negative_delivered_count(self):
        data = {**self.valid_data, "delivered": "-1"}
        self.assert_invalid_without_database_write(data)

    def test_add_rejects_non_numeric_opened_count(self):
        data = {**self.valid_data, "opened": "invalid"}
        self.assert_invalid_without_database_write(data)

    def test_add_saves_valid_data(self):
        with patch.object(EmailCampaign, "_db", return_value=self.database):
            EmailCampaign.add(10, self.valid_data)

        self.database.execute.assert_called_once_with(
            "INSERT INTO email_campaigns "
            "(business_id, subject, sent_on, sent, delivered, opened, clicked) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                10,
                "December Business Update",
                self.valid_data["sent_on"],
                1000,
                950,
                700,
                300,
            ),
        )


if __name__ == "__main__":
    unittest.main()
