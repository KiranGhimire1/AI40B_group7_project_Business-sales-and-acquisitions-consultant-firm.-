
"""Regression tests for product stock and sales model operations."""
import unittest
from unittest.mock import MagicMock, Mock, patch

from app.models.product import Product
from app.models.sale import Sale


class ProductSalesModelTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()

    # ---------- Product restocking ----------

    @patch.object(Product, "_db")
    def test_restock_rejects_zero_quantity(self, get_db):
        get_db.return_value = self.database

        with self.assertRaises(ValueError):
            Product.restock(1, 10, 0)

        self.database.execute.assert_not_called()

    @patch.object(Product, "_db")
    def test_restock_rejects_negative_quantity(self, get_db):
        get_db.return_value = self.database

        with self.assertRaises(ValueError):
            Product.restock(1, 10, -5)

        self.database.execute.assert_not_called()

    @patch.object(Product, "_db")
    def test_restock_rejects_fractional_quantity(self, get_db):
        get_db.return_value = self.database

        with self.assertRaises(ValueError):
            Product.restock(1, 10, 2.5)

        self.database.execute.assert_not_called()

    @patch.object(Product, "_db")
    def test_restock_accepts_positive_integer(self, get_db):
        get_db.return_value = self.database
        self.database.execute.return_value = (None, 1)

        self.assertTrue(Product.restock(1, 10, 5))
        self.database.execute.assert_called_once()

    # ---------- Product saving and validation ----------

    @patch.object(Product, "_db")
    def test_save_rejects_blank_product_name(self, get_db):
        with self.assertRaises(ValueError):
            Product.save(1, {
                "name": "",
                "unit_price": "100",
                "unit_cost": "50",
                "stock": "10",
                "lead_days": "14",
            })

        get_db.assert_not_called()

    @patch.object(Product, "_db")
    def test_save_rejects_zero_price(self, get_db):
        with self.assertRaises(ValueError):
            Product.save(1, {
                "name": "Laptop",
                "unit_price": "0",
                "unit_cost": "50",
                "stock": "10",
                "lead_days": "14",
            })

        get_db.assert_not_called()

    @patch.object(Product, "_db")
    def test_save_rejects_negative_stock(self, get_db):
        with self.assertRaises(ValueError):
            Product.save(1, {
                "name": "Laptop",
                "unit_price": "100",
                "unit_cost": "50",
                "stock": "-5",
                "lead_days": "14",
            })

        get_db.assert_not_called()

    @patch.object(Product, "_db")
    def test_save_rejects_fractional_stock(self, get_db):
        with self.assertRaises(ValueError):
            Product.save(1, {
                "name": "Laptop",
                "unit_price": "100",
                "unit_cost": "50",
                "stock": "2.5",
                "lead_days": "14",
            })

        get_db.assert_not_called()

    @patch.object(Product, "_db")
    def test_save_accepts_valid_product(self, get_db):
        get_db.return_value = self.database

        Product.save(1, {
            "name": "Laptop",
            "unit_price": "1000",
            "unit_cost": "700",
            "stock": "10",
            "lead_days": "14",
        })

        self.database.execute.assert_called_once()

    # ---------- Sales validation ----------

    @patch.object(Sale, "_db")
    def test_sale_rejects_zero_quantity_before_transaction(self, get_db):
        with self.assertRaises(ValueError):
            Sale.record(1, {
                "product_id": "10",
                "quantity": "0",
            })

        get_db.assert_not_called()

    @patch.object(Sale, "_db")
    def test_sale_rejects_negative_quantity_before_transaction(self, get_db):
        with self.assertRaises(ValueError):
            Sale.record(1, {
                "product_id": "10",
                "quantity": "-2",
            })

        get_db.assert_not_called()

    @patch.object(Sale, "_db")
    def test_sale_rejects_fractional_quantity_before_transaction(self, get_db):
        with self.assertRaises(ValueError):
            Sale.record(1, {
                "product_id": "10",
                "quantity": "2.5",
            })

        get_db.assert_not_called()

    # ---------- Sales recording and stock handling ----------

    @patch.object(Sale, "_db")
    def test_sale_records_and_deducts_stock(self, get_db):
        get_db.return_value = self.database
        cursor = Mock()

        self.database.transaction.return_value = MagicMock()
        self.database.transaction.return_value.__enter__.return_value = cursor

        cursor.fetchone.return_value = {
            "unit_price": 1000,
            "unit_cost": 600,
            "stock": 10,
        }

        result = Sale.record(1, {
            "product_id": "10",
            "quantity": "3",
            "sold_on": "2026-12-24",
            "channel": "store",
            "payment_method": "cash",
        })

        self.assertIsNone(result)
        self.assertEqual(cursor.execute.call_count, 3)
        self.assertIn(
            "stock = stock - %s",
            cursor.execute.call_args_list[1].args[0],
        )
        self.assertIn(
            "INSERT INTO sales",
            cursor.execute.call_args_list[2].args[0],
        )

    @patch.object(Sale, "_db")
    def test_sale_returns_remaining_stock_when_insufficient(self, get_db):
        get_db.return_value = self.database
        cursor = Mock()

        self.database.transaction.return_value = MagicMock()
        self.database.transaction.return_value.__enter__.return_value = cursor

        cursor.fetchone.return_value = {
            "unit_price": 1000,
            "unit_cost": 600,
            "stock": 2,
        }

        result = Sale.record(1, {
            "product_id": "10",
            "quantity": "5",
            "sold_on": "2026-12-24",
            "channel": "store",
            "payment_method": "cash",
        })

        self.assertEqual(result, 2)
        cursor.execute.assert_called_once()

    @patch.object(Sale, "_db")
    def test_sale_returns_zero_when_product_is_missing(self, get_db):
        get_db.return_value = self.database
        cursor = Mock()

        self.database.transaction.return_value = MagicMock()
        self.database.transaction.return_value.__enter__.return_value = cursor

        cursor.fetchone.return_value = None

        result = Sale.record(1, {
            "product_id": "999",
            "quantity": "1",
            "sold_on": "2026-12-24",
            "channel": "store",
            "payment_method": "cash",
        })

        self.assertEqual(result, 0)
        cursor.execute.assert_called_once()


if __name__ == "__main__":
    unittest.main()
