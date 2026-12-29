
"""Regression tests for watchlist persistence, visibility, and conversion."""

import unittest
from unittest.mock import Mock, call, patch

from app.models.listing import Listing
from app.models.watchlist import WatchlistItem


class WatchlistItemTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()

    def test_to_dict_returns_user_and_listing_ids(self):
        item = WatchlistItem(
            record_id=4,
            user_id=12,
            listing_id=25,
        )

        self.assertEqual(
            item.to_dict(),
            {"user_id": 12, "listing_id": 25},
        )

    def test_from_row_converts_database_row(self):
        row = {
            "id": 4,
            "user_id": 12,
            "listing_id": 25,
            "created_at": "2026-12-25 10:30:00",
        }

        item = WatchlistItem.from_row(row)

        self.assertIsInstance(item, WatchlistItem)
        self.assertEqual(item.id, 4)
        self.assertEqual(item._user_id, 12)
        self.assertEqual(item._listing_id, 25)
        self.assertEqual(item._created_at, "2026-12-25 10:30:00")

    def test_toggle_inserts_listing_when_not_already_saved(self):
        self.database.execute.side_effect = [
            (0, 0),
            (26, 1),
        ]

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            result = WatchlistItem.toggle(12, 25)

        self.assertTrue(result)
        self.assertEqual(self.database.execute.call_count, 2)
        self.assertEqual(
            self.database.execute.call_args_list,
            [
                call(
                    "DELETE FROM watchlist WHERE user_id = %s AND listing_id = %s",
                    (12, 25),
                ),
                call(
                    "INSERT INTO watchlist (user_id, listing_id) VALUES (%s, %s)",
                    (12, 25),
                ),
            ],
        )

    def test_toggle_removes_listing_when_already_saved(self):
        self.database.execute.return_value = (0, 1)

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            result = WatchlistItem.toggle(12, 25)

        self.assertFalse(result)
        self.database.execute.assert_called_once_with(
            "DELETE FROM watchlist WHERE user_id = %s AND listing_id = %s",
            (12, 25),
        )

    def test_toggle_does_not_insert_after_removing_listing(self):
        self.database.execute.return_value = (0, 1)

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            WatchlistItem.toggle(12, 25)

        self.assertEqual(self.database.execute.call_count, 1)

    def test_listing_ids_for_returns_set_of_visible_listing_ids(self):
        self.database.fetch_all.return_value = [
            {"listing_id": 25},
            {"listing_id": 31},
            {"listing_id": 42},
        ]

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            result = WatchlistItem.listing_ids_for(12)

        self.assertEqual(result, {25, 31, 42})

    def test_listing_ids_for_returns_empty_set_when_no_rows_exist(self):
        self.database.fetch_all.return_value = []

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            result = WatchlistItem.listing_ids_for(12)

        self.assertEqual(result, set())

    def test_listing_ids_for_filters_by_user_and_draft_visibility(self):
        self.database.fetch_all.return_value = []

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            WatchlistItem.listing_ids_for(12)

        self.database.fetch_all.assert_called_once_with(
            "SELECT w.listing_id FROM watchlist w JOIN listings l ON l.id = w.listing_id "
            "WHERE w.user_id = %s AND (l.status <> 'draft' AND l.verification = 'approved' OR l.seller_id = w.user_id)",
            (12,),
        )

    def test_listings_for_converts_rows_to_listing_objects(self):
        rows = [{"id": 25}, {"id": 31}]
        first_listing = Mock(spec=Listing)
        second_listing = Mock(spec=Listing)

        self.database.fetch_all.return_value = rows

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            with patch.object(
                Listing,
                "from_row",
                side_effect=[first_listing, second_listing],
            ) as from_row:
                result = WatchlistItem.listings_for(12)

        self.assertEqual(result, [first_listing, second_listing])
        self.assertEqual(from_row.call_args_list, [call(rows[0]), call(rows[1])])

    def test_listings_for_returns_empty_list_when_no_rows_exist(self):
        self.database.fetch_all.return_value = []

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            result = WatchlistItem.listings_for(12)

        self.assertEqual(result, [])

    def test_listings_for_uses_user_filter_and_draft_visibility(self):
        self.database.fetch_all.return_value = []

        with patch.object(WatchlistItem, "_db", return_value=self.database):
            WatchlistItem.listings_for(12)

        self.database.fetch_all.assert_called_once_with(
            "SELECT v.* FROM watchlist w JOIN v_listing_cards v ON v.id = w.listing_id "
            "WHERE w.user_id = %s AND (v.status <> 'draft' AND v.verification = 'approved' OR v.seller_id = w.user_id) "
            "ORDER BY w.created_at DESC",
            (12,),
        )


if __name__ == "__main__":
    unittest.main()
