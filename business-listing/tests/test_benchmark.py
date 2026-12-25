
"""Regression tests for industry benchmark comparison and retrieval."""

import unittest
from unittest.mock import Mock, patch

from app.models.benchmark import Benchmark


class BenchmarkTest(unittest.TestCase):
    def setUp(self):
        self.database = Mock()

    def make_benchmark(self, value=75.0, higher_is_better=True):
        return Benchmark(
            record_id=1,
            category_id=5,
            metric_code="recurring_revenue",
            label="Recurring Revenue",
            value=value,
            unit="pct",
            higher_is_better=higher_is_better,
        )

    def test_properties_return_benchmark_values(self):
        benchmark = self.make_benchmark()

        self.assertEqual(benchmark.metric_code, "recurring_revenue")
        self.assertEqual(benchmark.label, "Recurring Revenue")
        self.assertEqual(benchmark.value, 75.0)
        self.assertEqual(benchmark.unit, "pct")
        self.assertTrue(benchmark.higher_is_better)

    def test_to_dict_returns_benchmark_fields(self):
        benchmark = self.make_benchmark()

        self.assertEqual(
            benchmark.to_dict(),
            {
                "code": "recurring_revenue",
                "label": "Recurring Revenue",
                "value": 75.0,
                "unit": "pct",
                "higher_is_better": True,
            },
        )

    def test_from_row_converts_database_values(self):
        row = {
            "id": 1,
            "category_id": 5,
            "metric_code": "recurring_revenue",
            "label": "Recurring Revenue",
            "value": "75.50",
            "unit": "pct",
            "higher_is_better": 1,
        }

        benchmark = Benchmark.from_row(row)

        self.assertIsInstance(benchmark, Benchmark)
        self.assertEqual(benchmark.id, 1)
        self.assertEqual(benchmark._category_id, 5)
        self.assertEqual(benchmark.metric_code, "recurring_revenue")
        self.assertEqual(benchmark.value, 75.5)
        self.assertTrue(benchmark.higher_is_better)

    def test_compare_returns_neutral_score_for_missing_actual(self):
        benchmark = self.make_benchmark()

        self.assertEqual(benchmark.compare(None), 0.5)

    def test_compare_scores_higher_is_better_metric(self):
        benchmark = self.make_benchmark(value=100)

        self.assertEqual(benchmark.compare(50), 0.4)
        self.assertEqual(benchmark.compare(100), 0.8)

    def test_compare_caps_score_at_one(self):
        benchmark = self.make_benchmark(value=100)

        self.assertEqual(benchmark.compare(200), 1.0)

    def test_compare_clamps_negative_score_to_zero(self):
        benchmark = self.make_benchmark(value=100)

        self.assertEqual(benchmark.compare(-50), 0.0)

    def test_compare_handles_zero_benchmark_value(self):
        benchmark = self.make_benchmark(value=0)

        self.assertEqual(benchmark.compare(50), 0.8)

    def test_compare_scores_lower_is_better_metric(self):
        benchmark = self.make_benchmark(value=100, higher_is_better=False)

        self.assertEqual(benchmark.compare(200), 0.4)
        self.assertEqual(benchmark.compare(100), 0.8)

    def test_compare_handles_zero_actual_for_lower_is_better_metric(self):
        benchmark = self.make_benchmark(value=100, higher_is_better=False)

        self.assertEqual(benchmark.compare(0), 1.0)

    def test_is_beaten_by_returns_false_for_missing_actual(self):
        benchmark = self.make_benchmark()

        self.assertFalse(benchmark.is_beaten_by(None))

    def test_is_beaten_by_checks_higher_is_better_metric(self):
        benchmark = self.make_benchmark(value=75)

        self.assertTrue(benchmark.is_beaten_by(80))
        self.assertTrue(benchmark.is_beaten_by(75))
        self.assertFalse(benchmark.is_beaten_by(70))

    def test_is_beaten_by_checks_lower_is_better_metric(self):
        benchmark = self.make_benchmark(value=20, higher_is_better=False)

        self.assertTrue(benchmark.is_beaten_by(15))
        self.assertTrue(benchmark.is_beaten_by(20))
        self.assertFalse(benchmark.is_beaten_by(25))

    def test_for_category_returns_benchmarks_keyed_by_metric_code(self):
        rows = [
            {
                "id": 1,
                "category_id": 5,
                "metric_code": "recurring_revenue",
                "label": "Recurring Revenue",
                "value": 75,
                "unit": "pct",
                "higher_is_better": 1,
            },
            {
                "id": 2,
                "category_id": 5,
                "metric_code": "customer_churn",
                "label": "Customer Churn",
                "value": 5,
                "unit": "pct",
                "higher_is_better": 0,
            },
        ]
        self.database.fetch_all.return_value = rows

        with patch.object(Benchmark, "_db", return_value=self.database):
            result = Benchmark.for_category(5)

        self.assertEqual(
            set(result),
            {"recurring_revenue", "customer_churn"},
        )
        self.assertTrue(
            all(isinstance(item, Benchmark) for item in result.values())
        )
        self.assertFalse(result["customer_churn"].higher_is_better)

    def test_for_category_returns_empty_dict_when_no_benchmarks_exist(self):
        self.database.fetch_all.return_value = []

        with patch.object(Benchmark, "_db", return_value=self.database):
            result = Benchmark.for_category(5)

        self.assertEqual(result, {})

    def test_for_category_filters_by_category_and_sort_order(self):
        self.database.fetch_all.return_value = []

        with patch.object(Benchmark, "_db", return_value=self.database):
            Benchmark.for_category(5)

        self.database.fetch_all.assert_called_once_with(
            "SELECT * FROM industry_benchmarks WHERE category_id = %s ORDER BY sort_order",
            (5,),
        )


if __name__ == "__main__":
    unittest.main()
