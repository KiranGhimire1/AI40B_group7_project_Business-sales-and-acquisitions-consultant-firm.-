import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "app/static/JS/voice.js").read_text(encoding="utf-8")
METHOD = SOURCE.split("async sayNepali(text)", 1)[1].split("\n    stop()", 1)[0]

class NepaliVoiceCleanupTest(unittest.TestCase):
    def test_audio_context_is_cleaned_up_in_finally(self):
        self.assertIn("finally {", METHOD)
        self.assertIn("context.close()", METHOD)

    def test_stopped_playback_is_checked_after_audio_download(self):
        self.assertIn("if (turn !== this.turn) return;", METHOD)

    def test_current_context_reference_is_cleared(self):
        self.assertIn("if (this.context === context) this.context = null;", METHOD)

    def test_playback_completion_callback_is_cleared(self):
        self.assertIn("this.finish = null;", METHOD)

if __name__ == "__main__":
    unittest.main()
