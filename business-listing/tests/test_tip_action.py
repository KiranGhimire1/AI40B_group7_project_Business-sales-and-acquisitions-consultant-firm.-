
"""Regression tests for deal tip action persistence and conversion."""

import unittest
from datetime import datetime
from unittest.mock import Mock, patch

from app.models.tip_action import TipAction


class TipActionTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()
        self.applied_at = datetime(2026, 12, 25, 11, 30, 0)

        self.valid_row = {
            "id": 7,
            "user_id": 12,
            "tip_code": "improve_margin",
            "applied_at": self.applied_at,
        }

    def test_to_dict_returns_tip_code_and_formatted_timestamp(self):
        action = TipAction.from_row(self.valid_row)

        self.assertEqual(
            action.to_dict(),
            {
                "tip_code": "improve_margin",
                "applied_at": "2026-12-25T11:30:00",
            },
        )

    def test_from_row_converts_database_row(self):
        action = TipAction.from_row(self.valid_row)

        self.assertIsInstance(action, TipAction)
        self.assertEqual(action.id, 7)
        self.assertEqual(action._user_id, 12)
        self.assertEqual(action._tip_code, "improve_margin")
        self.assertEqual(action._applied_at, self.applied_at)

    def test_applied_codes_returns_set_of_tip_codes(self):
        self.database.fetch_all.return_value = [
            {"tip_code": "improve_margin"},
            {"tip_code": "reduce_costs"},
            {"tip_code": "improve_cashflow"},
        ]

        with patch.object(TipAction, "_db", return_value=self.database):
            codes = TipAction.applied_codes(12)

        self.assertEqual(
            codes,
            {"improve_margin", "reduce_costs", "improve_cashflow"},
        )

    def test_applied_codes_returns_empty_set_when_no_rows_exist(self):
        self.database.fetch_all.return_value = []

        with patch.object(TipAction, "_db", return_value=self.database):
            codes = TipAction.applied_codes(12)

        self.assertEqual(codes, set())

    def test_applied_codes_queries_only_requested_user(self):
        self.database.fetch_all.return_value = []

        with patch.object(TipAction, "_db", return_value=self.database):
            TipAction.applied_codes(25)

        self.database.fetch_all.assert_called_once_with(
            "SELECT tip_code FROM tip_actions WHERE user_id = %s",
            (25,),
        )

    def test_toggle_inserts_tip_when_not_already_applied(self):
        self.database.execute.side_effect = [
            (1, 0),
            (1, 1),
        ]

        with patch.object(TipAction, "_db", return_value=self.database):
            result = TipAction.toggle(12, "improve_margin")

        self.assertTrue(result)
        self.assertEqual(self.database.execute.call_count, 2)
        self.database.execute.assert_any_call(
            "DELETE FROM tip_actions WHERE user_id = %s AND tip_code = %s",
            (12, "improve_margin"),
        )
        self.database.execute.assert_any_call(
            "INSERT INTO tip_actions (user_id, tip_code) VALUES (%s, %s)",
            (12, "improve_margin"),
        )

    def test_toggle_removes_tip_when_already_applied(self):
        self.database.execute.return_value = (1, 1)

        with patch.object(TipAction, "_db", return_value=self.database):
            result = TipAction.toggle(12, "improve_margin")

        self.assertFalse(result)
        self.database.execute.assert_called_once_with(
            "DELETE FROM tip_actions WHERE user_id = %s AND tip_code = %s",
            (12, "improve_margin"),
        )

    def test_toggle_does_not_insert_when_tip_was_removed(self):
        self.database.execute.return_value = (1, 1)

        with patch.object(TipAction, "_db", return_value=self.database):
            TipAction.toggle(12, "improve_margin")

        self.assertEqual(self.database.execute.call_count, 1)

    def test_toggle_inserts_for_correct_user_and_tip(self):
        self.database.execute.side_effect = [
            (1, 0),
            (1, 1),
        ]

        with patch.object(TipAction, "_db", return_value=self.database):
            TipAction.toggle(35, "reduce_costs")

        insert_call = self.database.execute.call_args_list[1]

        self.assertEqual(
            insert_call.args[1],
            (35, "reduce_costs"),
        )


if __name__ == "__main__":
    unittest.main()
