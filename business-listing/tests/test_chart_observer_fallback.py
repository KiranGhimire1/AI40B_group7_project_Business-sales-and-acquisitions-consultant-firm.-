import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "app/static/JS/charts.js").read_text(encoding="utf-8")

class ChartObserverFallbackTest(unittest.TestCase):
    def test_observer_support_is_checked(self):
        self.assertIn('typeof IntersectionObserver !== "function"', SOURCE)

    def test_chart_is_revealed_without_observer_support(self):
        fallback = SOURCE.split("function drawWhenSeen(el) {", 1)[1].split("class LineChart", 1)[0]
        self.assertIn('el.classList.add("is-seen");', fallback)
        self.assertIn("return;", fallback)

    def test_observer_still_handles_supported_browsers(self):
        self.assertIn("new IntersectionObserver(", SOURCE)
        self.assertIn(".observe(el);", SOURCE)

if __name__ == "__main__":
    unittest.main()
