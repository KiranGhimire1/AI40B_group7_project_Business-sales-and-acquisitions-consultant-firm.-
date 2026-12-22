"""Checks on the HTML templates."""
import unittest
from pathlib import Path

TEMPLATES = Path(__file__).parent.parent / "templates"


class ScriptsTest(unittest.TestCase):
    def test_pages_do_not_load_a_base_script_again(self):
        """Loaded twice, listings.js saves and un-saves a listing with one click."""
        for page in TEMPLATES.rglob("*.html"):
            if page.name != "base.html":
                self.assertNotIn("js/listings.js", page.read_text(encoding="utf-8"), page.name)


if __name__ == "__main__":
    unittest.main()
