
"""Regression tests for email campaign validation and database operations."""

import unittest
from datetime import date, timedelta
from unittest.mock import Mock, patch

from app.models.email_campaign import EmailCampaign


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

    # ---------- Validation and insertion tests ----------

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

    # ---------- Retrieval and conversion tests ----------

    def test_from_row_converts_database_counts_to_integers(self):
        row = {
            "id": 15,
            "subject": "December Business Update",
            "sent_on": date.today(),
            "sent": "1000",
            "delivered": "950",
            "opened": "700",
            "clicked": "300",
        }

        campaign = EmailCampaign.from_row(row)

        self.assertIsInstance(campaign, EmailCampaign)
        self.assertEqual(campaign._id, 15)
        self.assertEqual(campaign._subject, "December Business Update")
        self.assertEqual(campaign._sent_on, row["sent_on"])
        self.assertEqual(campaign._sent, 1000)
        self.assertEqual(campaign._delivered, 950)
        self.assertEqual(campaign._opened, 700)
        self.assertEqual(campaign._clicked, 300)

    def test_to_dict_returns_campaign_details(self):
        sent_date = date.today()
        campaign = EmailCampaign(
            record_id=15,
            subject="December Business Update",
            sent_on=sent_date,
            sent=1000,
            delivered=950,
            opened=700,
            clicked=300,
        )

        self.assertEqual(
            campaign.to_dict(),
            {
                "id": 15,
                "subject": "December Business Update",
                "sent_on": sent_date.isoformat(),
                "sent": 1000,
                "delivered": 950,
                "opened": 700,
                "clicked": 300,
            },
        )

    # ---------- Aggregation tests ----------

    def test_totals_returns_campaign_statistics(self):
        self.database.fetch_one.return_value = {
            "campaigns": 5,
            "sent": 5000,
            "delivered": 4750,
            "opened": 3500,
            "clicked": 1500,
        }

        start = date(2026, 1, 1)
        end = date(2026, 12, 31)

        with patch.object(EmailCampaign, "_db", return_value=self.database):
            totals = EmailCampaign.totals(10, start, end)

        self.assertEqual(
            totals,
            {
                "campaigns": 5,
                "sent": 5000,
                "delivered": 4750,
                "opened": 3500,
                "clicked": 1500,
            },
        )

        query, params = self.database.fetch_one.call_args.args
        self.assertIn("WHERE business_id = %s", query)
        self.assertIn("sent_on BETWEEN %s AND %s", query)
        self.assertEqual(params, (10, start, end))

    def test_totals_converts_empty_aggregate_values_to_zero(self):
        self.database.fetch_one.return_value = {
            "campaigns": 0,
            "sent": None,
            "delivered": None,
            "opened": None,
            "clicked": None,
        }

        with patch.object(EmailCampaign, "_db", return_value=self.database):
            totals = EmailCampaign.totals(
                10, date(2026, 1, 1), date(2026, 12, 31)
            )

        self.assertEqual(
            totals,
            {
                "campaigns": 0,
                "sent": 0,
                "delivered": 0,
                "opened": 0,
                "clicked": 0,
            },
        )


if __name__ == "__main__":
    unittest.main()
