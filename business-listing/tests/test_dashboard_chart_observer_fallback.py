import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "app/static/JS/dashboard.js").read_text(encoding="utf-8")


class DashboardChartObserverFallbackTest(unittest.TestCase):
    def test_observer_support_is_checked(self):
        self.assertIn('typeof IntersectionObserver !== "function"', SOURCE)

    def test_charts_are_revealed_without_observer_support(self):
        play = SOURCE.split("play() {", 1)[1].split("root() {", 1)[0]
        fallback = play.split('if (typeof IntersectionObserver !== "function")', 1)[1]
        self.assertIn('this.el.classList.add("is-seen");', fallback)
        self.assertIn("return;", fallback)

    def test_supported_browsers_keep_observer_animation(self):
        self.assertIn("new IntersectionObserver(", SOURCE)
        self.assertIn("{ threshold: 0.35 }", SOURCE)
        self.assertIn(".observe(this.el);", SOURCE)


if __name__ == "__main__":
    unittest.main()
