import unittest
from pathlib import Path

SOURCE = (
    Path(__file__).resolve().parents[1] / "app/static/JS/power.js"
).read_text(encoding="utf-8")

METHOD = SOURCE.split("static hasGraphicsCard()", 1)[1].split(
    "\n    static use(", 1
)[0]


class PowerGraphicsDetectionTest(unittest.TestCase):
    def test_missing_graphics_context_returns_false(self):
        self.assertIn("if (!gl) return false;", METHOD)

    def test_graphics_errors_fall_back_safely(self):
        self.assertIn("catch {", METHOD)
        self.assertIn("return false;", METHOD)

    def test_unknown_renderer_is_not_assumed_safe(self):
        self.assertIn("if (!name) return false;", METHOD)

    def test_software_renderers_are_rejected(self):
        self.assertIn("swiftshader|llvmpipe|software|basic render", METHOD)

    def test_graphics_context_is_released(self):
        self.assertIn("WEBGL_lose_context", METHOD)
        self.assertIn("release.loseContext()", METHOD)


if __name__ == "__main__":
    unittest.main()
