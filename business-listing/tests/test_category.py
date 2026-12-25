
"""Regression tests for category conversion and database queries."""

import unittest
from unittest.mock import Mock, patch

from app.models.category import Category


class CategoryTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()

    def test_properties_return_category_values(self):
        category = Category(1, "Technology", "technology", 4.5, 12)

        self.assertEqual(category.name, "Technology")
        self.assertEqual(category.slug, "technology")
        self.assertEqual(category.default_multiple, 4.5)
        self.assertEqual(category.listing_count, 12)

    def test_to_dict_returns_all_category_fields(self):
        category = Category(1, "Technology", "technology", 4.5, 12)

        self.assertEqual(
            category.to_dict(),
            {
                "id": 1,
                "name": "Technology",
                "slug": "technology",
                "default_multiple": 4.5,
                "listing_count": 12,
            },
        )

    def test_from_row_converts_database_values(self):
        row = {
            "id": 1,
            "name": "Technology",
            "slug": "technology",
            "default_multiple": "4.50",
            "listing_count": 12,
        }

        category = Category.from_row(row)

        self.assertIsInstance(category, Category)
        self.assertEqual(category.id, 1)
        self.assertEqual(category.name, "Technology")
        self.assertEqual(category.default_multiple, 4.5)
        self.assertEqual(category.listing_count, 12)

    def test_from_row_defaults_missing_listing_count_to_zero(self):
        row = {
            "id": 2,
            "name": "Retail",
            "slug": "retail",
            "default_multiple": "3.00",
        }

        category = Category.from_row(row)

        self.assertEqual(category.listing_count, 0)

    def test_from_row_defaults_null_listing_count_to_zero(self):
        row = {
            "id": 2,
            "name": "Retail",
            "slug": "retail",
            "default_multiple": "3.00",
            "listing_count": None,
        }

        category = Category.from_row(row)

        self.assertEqual(category.listing_count, 0)

    def test_all_converts_database_rows_to_categories(self):
        rows = [
            {
                "id": 1,
                "name": "Technology",
                "slug": "technology",
                "default_multiple": 4.5,
                "listing_count": 5,
            },
            {
                "id": 2,
                "name": "Retail",
                "slug": "retail",
                "default_multiple": 3.0,
                "listing_count": 8,
            },
        ]
        self.database.fetch_all.return_value = rows

        with patch.object(Category, "_db", return_value=self.database):
            categories = Category.all()

        self.assertEqual(len(categories), 2)
        self.assertTrue(all(isinstance(item, Category) for item in categories))
        self.assertEqual(
            [item.name for item in categories],
            ["Technology", "Retail"],
        )

    def test_all_returns_empty_list_when_no_categories_exist(self):
        self.database.fetch_all.return_value = []

        with patch.object(Category, "_db", return_value=self.database):
            result = Category.all()

        self.assertEqual(result, [])

    def test_all_counts_only_active_listings_and_groups_categories(self):
        self.database.fetch_all.return_value = []

        with patch.object(Category, "_db", return_value=self.database):
            Category.all()

        query = self.database.fetch_all.call_args.args[0]
        self.assertIn("LEFT JOIN listings", query)
        self.assertIn("l.status = 'active'", query)
        self.assertIn("GROUP BY c.id", query)
        self.assertIn("ORDER BY c.name", query)

    def test_ids_returns_category_id_set(self):
        self.database.fetch_all.return_value = [
            {"id": 1},
            {"id": 2},
            {"id": 3},
        ]

        with patch.object(Category, "_db", return_value=self.database):
            result = Category.ids()

        self.assertEqual(result, {1, 2, 3})

    def test_ids_returns_empty_set_when_no_categories_exist(self):
        self.database.fetch_all.return_value = []

        with patch.object(Category, "_db", return_value=self.database):
            result = Category.ids()

        self.assertEqual(result, set())


if __name__ == "__main__":
    unittest.main()
