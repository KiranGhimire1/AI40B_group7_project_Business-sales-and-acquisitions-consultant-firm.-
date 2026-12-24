import unittest
from pathlib import Path

SOURCE = (
    Path(__file__).resolve().parents[1] / "app/static/JS/elephant.js"
).read_text(encoding="utf-8")

METHOD = SOURCE.split("static async load()", 1)[1].split(
    "\n    walk(seconds)", 1
)[0]


class ElephantAssetFallbackTest(unittest.TestCase):
    def test_primary_sprite_loads_independently(self):
        self.assertIn('picture(window.Power.picture("elephant"))', METHOD)

    def test_optional_movement_asset_loads_separately(self):
        self.assertIn('picture(window.Power.picture("elephantSteps"))', METHOD)

    def test_failed_optional_asset_uses_fallback(self):
        self.assertIn("catch (error)", METHOD)
        self.assertIn("return new Elephant(sheet);", METHOD)


if __name__ == "__main__":
    unittest.main()
