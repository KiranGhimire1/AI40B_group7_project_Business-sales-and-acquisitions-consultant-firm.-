"""Regression tests for activity log model conversion and database operations."""

import unittest
from datetime import datetime
from unittest.mock import Mock, patch

from app.models.activity_log import ActivityLog


class ActivityLogTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()
        self.created_at = datetime(2026, 12, 25, 10, 30, 0)

        self.valid_row = {
            "id": 12,
            "user_id": 5,
            "action": "login",
            "detail": "Successful sign in",
            "ip_address": "127.0.0.1",
            "created_at": self.created_at,
        }

    def test_known_action_returns_readable_label(self):
        log = ActivityLog(action="login")

        self.assertEqual(log.label, "Signed in")

    def test_unknown_action_is_used_as_label(self):
        log = ActivityLog(action="custom_event")

        self.assertEqual(log.label, "custom_event")

    def test_detail_defaults_to_empty_string(self):
        log = ActivityLog(detail=None)

        self.assertEqual(log.detail, "")

    def test_ip_address_defaults_to_dash(self):
        log = ActivityLog(ip_address=None)

        self.assertEqual(log.ip_address, "-")

    def test_properties_return_stored_values(self):
        log = ActivityLog(
            record_id=12,
            user_id=5,
            action="logout",
            detail="Session ended",
            ip_address="192.168.1.10",
            created_at=self.created_at,
        )

        self.assertEqual(log.id, 12)
        self.assertEqual(log.action, "logout")
        self.assertEqual(log.detail, "Session ended")
        self.assertEqual(log.ip_address, "192.168.1.10")
        self.assertEqual(log.created_at, self.created_at)

    def test_to_dict_returns_expected_activity_data(self):
        log = ActivityLog.from_row(self.valid_row)

        self.assertEqual(
            log.to_dict(),
            {
                "action": "login",
                "label": "Signed in",
                "detail": "Successful sign in",
                "ip": "127.0.0.1",
                "at": "2026-12-25T10:30:00",
            },
        )

    def test_from_row_converts_database_row(self):
        log = ActivityLog.from_row(self.valid_row)

        self.assertIsInstance(log, ActivityLog)
        self.assertEqual(log.id, 12)
        self.assertEqual(log._user_id, 5)
        self.assertEqual(log.action, "login")
        self.assertEqual(log.detail, "Successful sign in")
        self.assertEqual(log.ip_address, "127.0.0.1")
        self.assertEqual(log.created_at, self.created_at)

    def test_record_inserts_activity(self):
        with patch.object(ActivityLog, "_db", return_value=self.database):
            ActivityLog.record(5, "login", "127.0.0.1", "Signed in")

        self.database.execute.assert_called_once_with(
            "INSERT INTO activity_log (user_id, action, detail, ip_address) "
            "VALUES (%s, %s, %s, %s)",
            (5, "login", "Signed in", "127.0.0.1"),
        )

    def test_record_truncates_detail_to_150_characters(self):
        detail = "A" * 175

        with patch.object(ActivityLog, "_db", return_value=self.database):
            ActivityLog.record(5, "listing_create", "127.0.0.1", detail)

        parameters = self.database.execute.call_args.args[1]

        self.assertEqual(len(parameters[2]), 150)
        self.assertEqual(parameters[2], "A" * 150)

    def test_record_converts_empty_detail_to_none(self):
        with patch.object(ActivityLog, "_db", return_value=self.database):
            ActivityLog.record(5, "login", "127.0.0.1", "")

        parameters = self.database.execute.call_args.args[1]

        self.assertIsNone(parameters[2])

    def test_record_accepts_missing_ip_and_detail(self):
        with patch.object(ActivityLog, "_db", return_value=self.database):
            ActivityLog.record(5, "logout")

        parameters = self.database.execute.call_args.args[1]

        self.assertEqual(parameters, (5, "logout", None, None))

    def test_recent_for_returns_activity_objects(self):
        self.database.fetch_all.return_value = [
            self.valid_row,
            {
                **self.valid_row,
                "id": 13,
                "action": "logout",
                "detail": None,
            },
        ]

        with patch.object(ActivityLog, "_db", return_value=self.database):
            logs = ActivityLog.recent_for(5)

        self.assertEqual(len(logs), 2)
        self.assertTrue(all(isinstance(log, ActivityLog) for log in logs))
        self.assertEqual(logs[0].action, "login")
        self.assertEqual(logs[1].action, "logout")
        self.assertEqual(logs[1].detail, "")

    def test_recent_for_uses_user_filter_and_default_limit(self):
        self.database.fetch_all.return_value = []

        with patch.object(ActivityLog, "_db", return_value=self.database):
            logs = ActivityLog.recent_for(5)

        self.assertEqual(logs, [])
        self.database.fetch_all.assert_called_once_with(
            "SELECT * FROM activity_log WHERE user_id = %s "
            "ORDER BY created_at DESC, id DESC LIMIT %s",
            (5, 30),
        )

    def test_recent_for_accepts_custom_limit(self):
        self.database.fetch_all.return_value = []

        with patch.object(ActivityLog, "_db", return_value=self.database):
            ActivityLog.recent_for(8, limit=10)

        self.database.fetch_all.assert_called_once_with(
            "SELECT * FROM activity_log WHERE user_id = %s "
            "ORDER BY created_at DESC, id DESC LIMIT %s",
            (8, 10),
        )


if __name__ == "__main__":
    unittest.main()
