from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "app/static/JS/assistant.js").read_text(encoding="utf-8")


class AssistantReliabilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        start = SOURCE.index("    async ask(text, aloud = false) {")
        end = SOURCE.index("\n    async fetch(question)", start)
        cls.ask_method = SOURCE[start:end]

    def test_ask_uses_error_recovery(self):
        self.assertIn("} catch (err) {", self.ask_method)
        self.assertIn("Something went wrong. Please try again.", self.ask_method)

    def test_send_button_is_restored_in_finally(self):
        self.assertIn("} finally {", self.ask_method)
        self.assertIn("this.send.disabled = false;", self.ask_method)

    def test_thinking_state_is_removed_after_completion(self):
        self.assertIn('this.panel.classList.remove("is-thinking");', self.ask_method)

    def test_reply_thinking_state_is_removed_after_error(self):
        self.assertIn('reply.classList.remove("is-thinking");', self.ask_method)

    def test_error_message_uses_safe_sentence_renderer(self):
        self.assertIn("AssistantChat.sentence(", self.ask_method)


if __name__ == "__main__":
    unittest.main()
