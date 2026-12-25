import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "app/static/JS/charts.js").read_text(encoding="utf-8")

class ZeroValueBarChartTest(unittest.TestCase):
    def test_zero_values_use_nonzero_scale(self):
        self.assertIn("Math.max(...items.map((i) => Math.abs(i.value))) || 1;", SOURCE)

    def test_bar_width_uses_safe_scale(self):
        self.assertIn("(Math.abs(item.value) / most) * (both ? 50 : 100)", SOURCE)

if __name__ == "__main__":
    unittest.main()
