import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "app/static/JS/charts.js").read_text(encoding="utf-8")

class ChartResizeObserverTest(unittest.TestCase):
    def test_resize_observer_is_feature_detected(self):
        self.assertIn('typeof ResizeObserver === "function"', SOURCE)

    def test_chart_still_draws_before_resize_observer_check(self):
        constructor = SOURCE.split("constructor(el, points, lines, height, label) {", 1)[1].split("static day", 1)[0]
        self.assertLess(constructor.index("this.draw();"), constructor.index("typeof ResizeObserver"))

    def test_resize_observer_keeps_responsive_redraw(self):
        self.assertIn("if (el.clientWidth !== this.width) this.draw();", SOURCE)

if __name__ == "__main__":
    unittest.main()
