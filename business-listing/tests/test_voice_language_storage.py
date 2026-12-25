import unittest
from pathlib import Path

SOURCE = (
    Path(__file__).resolve().parents[1] / "app/static/JS/assistant.js"
).read_text(encoding="utf-8")

class VoiceLanguageStorageTest(unittest.TestCase):
    def test_language_read_is_protected(self):
        self.assertIn('localStorage.getItem("voice-language")', SOURCE)
        self.assertIn('savedLanguage = "en";', SOURCE)

    def test_language_write_is_protected(self):
        self.assertIn('localStorage.setItem("voice-language", language);', SOURCE)
        self.assertIn("this.language = language;", SOURCE)

    def test_storage_errors_are_caught(self):
        self.assertGreaterEqual(SOURCE.count("catch {"), 2)


if __name__ == "__main__":
    unittest.main()
