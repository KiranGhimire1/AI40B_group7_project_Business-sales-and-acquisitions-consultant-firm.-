import unittest
from unittest.mock import Mock, patch

from models.financial_record import FinancialRecord


class FinancialRecordTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()
        self.valid_data = {
            "fiscal_year": "2025",
            "revenue": "5000000",
            "ebitda": "1000000",
            "gross_profit": "2500000",
            "recurring_revenue_pct": "60",
            "top_customer_pct": "25",
            "owner_hours_per_week": "40",
            "marketing_spend": "200000",
            "new_customers": "100",
        }

    def assert_invalid_without_database_write(self, field, value):
        invalid_data = dict(self.valid_data)
        invalid_data[field] = value

        with patch.object(FinancialRecord, "_db") as get_db:
            with self.assertRaises(ValueError):
                FinancialRecord.upsert(10, invalid_data)

        get_db.assert_not_called()

    def test_upsert_rejects_missing_revenue(self):
        self.assert_invalid_without_database_write("revenue", "")

    def test_upsert_rejects_zero_revenue(self):
        self.assert_invalid_without_database_write("revenue", "0")

    def test_upsert_rejects_negative_marketing_spend(self):
        self.assert_invalid_without_database_write("marketing_spend", "-1")

    def test_upsert_rejects_percentage_above_100(self):
        self.assert_invalid_without_database_write("recurring_revenue_pct", "101")

    def test_upsert_rejects_fractional_fiscal_year(self):
        self.assert_invalid_without_database_write("fiscal_year", "2025.5")

    def test_upsert_rejects_fractional_customer_count(self):
        self.assert_invalid_without_database_write("new_customers", "10.5")

    def test_upsert_rejects_ebitda_above_revenue(self):
        self.assert_invalid_without_database_write("ebitda", "6000000")

    def test_upsert_rejects_gross_profit_above_revenue(self):
        self.assert_invalid_without_database_write("gross_profit", "6000000")

    def test_upsert_allows_negative_ebitda(self):
        with patch.object(FinancialRecord, "_db", return_value=self.database):
            year = FinancialRecord.upsert(
                10,
                {**self.valid_data, "ebitda": "-500000"},
            )

        self.assertEqual(year, 2025)
        self.database.execute.assert_called_once()

    def test_upsert_saves_valid_financial_data(self):
        with patch.object(FinancialRecord, "_db", return_value=self.database):
            year = FinancialRecord.upsert(10, self.valid_data)

        self.assertEqual(year, 2025)
        self.database.execute.assert_called_once()

        query, params = self.database.execute.call_args.args
        self.assertIn("INSERT INTO financials", query)
        self.assertEqual(params[0:2], (10, 2025))


if __name__ == "__main__":
    unittest.main()