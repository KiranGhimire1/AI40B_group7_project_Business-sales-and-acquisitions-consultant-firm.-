import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "app" / "static" / "JS" / "listings.js").read_text(encoding="utf-8")
WATCH = SOURCE.split("class WatchButton {", 1)[1].split("class ListingSearch {", 1)[0]


class WatchButtonReliabilityTest(unittest.TestCase):
    def test_pending_set_prevents_duplicate_requests(self):
        self.assertIn("static pending = new Set();", WATCH)
        self.assertIn("WatchButton.pending.has(id)", WATCH)
        self.assertIn("WatchButton.pending.add(id)", WATCH)

    def test_all_buttons_for_the_same_listing_are_disabled(self):
        self.assertIn('document.querySelectorAll("[data-watch]")', WATCH)
        self.assertIn("button.dataset.watch === id", WATCH)
        self.assertIn("buttons.forEach((button) => {", WATCH)

    def test_watch_request_uses_encoded_listing_id(self):
        self.assertIn('encodeURIComponent(id) + "/watch"', WATCH)

    def test_pending_lock_is_released_in_finally(self):
        self.assertIn("finally {", WATCH)
        self.assertIn("WatchButton.pending.delete(id)", WATCH)

    def test_original_disabled_states_are_restored(self):
        self.assertIn("const previousStates = buttons.map", WATCH)
        self.assertIn("button.disabled = previousStates[index]", WATCH)

    def test_all_matching_buttons_receive_the_saved_state(self):
        self.assertIn('button.classList.toggle("is-on", data.saved)', WATCH)
        self.assertIn('"aria-pressed"', WATCH)


if __name__ == "__main__":
    unittest.main()
