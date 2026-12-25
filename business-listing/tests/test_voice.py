"""Tests for the microphone routes, the voice models and their download."""
import hashlib
import io
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy

from app.models.ai.download import Model
from app import create_app
from app.models import User
from app.models.services.assistant import Assistant
from app.models.services.voice import Voice


def recording(seconds=1.0, rate=Voice.RATE):
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(bytes(int(seconds * rate) * 2))
    return file.getvalue()


class FakeVoice:
    """Remembers what it was given to hear, and always hears the same."""

    def hear(self, samples, language):
        self.heard = (len(samples), language)
        return "what are my profits"

    def say_wav(self, text):
        return b"RIFF" + text.encode()


class VoiceRoutesTest(unittest.TestCase):
    def setUp(self):
        self.voice = FakeVoice()
        user = User(1, "Test Owner", "test@example.com", "hash")
        for target, fake in {"app.controllers.voice_controller.voice": lambda: self.voice,
                             "app.models.User.find_by_id": lambda _id: user}.items():
            patcher = patch(target, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        app = create_app()
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session.update(user_id=1, login_stamp=user.login_stamp, run=app.config["RUN_ID"], csrf="token")

    def post(self, path, token="token", **options):
        return self.client.post(path, headers={"X-CSRF-Token": token}, **options)

    def test_hears_a_question(self):
        reply = self.post("/api/voice/hear?language=ne", data=recording())
        self.assertEqual(reply.get_json(), {"ok": True, "text": "what are my profits"})
        self.assertEqual(self.voice.heard, (Voice.RATE, "ne"))

    def test_refuses_what_is_not_a_recording(self):
        for data in (b"", b"hello", recording(rate=8000), recording()[:20]):
            self.assertEqual(self.post("/api/voice/hear", data=data).status_code, 400)

    def test_long_recordings_are_cut(self):
        self.post("/api/voice/hear", data=recording(20))
        self.assertEqual(self.voice.heard[0], Voice.LONGEST * Voice.RATE)

    def test_speaks_nepali(self):
        reply = self.post("/api/voice/say", json={"text": "नमस्ते"})
        self.assertEqual((reply.status_code, reply.mimetype), (200, "audio/wav"))
        self.assertEqual(self.post("/api/voice/say", json={"text": "a" * 601}).status_code, 400)

    def test_needs_the_security_token_and_a_login(self):
        for path in ("/api/voice/wake", "/api/voice/hear", "/api/voice/say"):
            self.assertEqual(self.post(path, token="wrong").status_code, 400)
        with self.client.session_transaction() as session:
            session.clear()
        self.assertIn(self.post("/api/voice/hear", data=recording()).status_code, (302, 401))

    def test_says_when_the_files_are_missing(self):
        self.voice = None
        self.assertEqual(self.post("/api/voice/hear", data=recording()).status_code, 503)

    def test_only_home_may_use_the_microphone(self):
        self.assertIn("microphone=()", self.client.get("/login").headers["Permissions-Policy"])
        with patch("app.controllers.overview_controller.Business.for_owner", lambda _id: None):
            self.assertIn("microphone=(self)", self.client.get("/home").headers["Permissions-Policy"])


class VoiceTest(unittest.TestCase):
    def heard(self, text, language="en"):
        """What the app makes of the words that the listening model wrote down."""
        class Stream:
            result = type("Result", (), {"text": text})

            def accept_waveform(self, rate, samples):
                pass
        ears = type("Ears", (), {"create_stream": lambda _: Stream(), "decode_stream": lambda *_: None})()
        with patch.object(Voice, "_Voice__english_ears", ears), patch.object(Voice, "_Voice__nepali_ears", ears):
            return Voice().hear(numpy.zeros(10), language)

    def test_corrects_names_the_listener_does_not_know(self):
        self.assertEqual(self.heard(" Compare Isua and Calty"), "Compare eSewa and Khalti")
        self.assertEqual(self.heard("What are my prophets?"), "What are my profits?")
        self.assertEqual(self.heard("How much came from phone pay?"), "How much came from Fonepay?")

    def test_ignores_noise(self):
        self.assertEqual(self.heard("[MUSIC PLAYING]"), "")
        self.assertEqual(self.heard("money " * 17), "")

    @unittest.skipUnless(Voice.is_ready(), "the voice models are not downloaded")
    def test_the_real_models_understand_each_other(self):
        voice = Voice()
        samples, rate = voice.say("मेरो नाफा कति भयो")
        heard = voice.hear(samples, "ne", rate)
        # The voice sounds a little different every time, so a vowel may change. The meaning may not.
        self.assertEqual(Assistant(SimpleNamespace(products=[])).topic_of(heard), "Profit", heard)


class DownloadTest(unittest.TestCase):
    def fetch(self, data, name="model.bin", fingerprint=None):
        with tempfile.TemporaryDirectory() as folder:
            model = Model(Path(folder), "someone/model", "1", lambda _name: True)
            reply = unittest.mock.MagicMock()
            reply.__enter__.return_value.read.side_effect = io.BytesIO(data).read
            with patch("urllib.request.urlopen", return_value=reply):
                try:
                    model.fetch((name, len(data), fingerprint or hashlib.sha256(data).hexdigest()))
                finally:
                    self.left = [file.name for file in Path(folder).iterdir() if file.name != name]
            return (Path(folder) / name).read_bytes()

    def test_keeps_only_the_published_file(self):
        self.assertEqual(self.fetch(b"right"), b"right")
        with self.assertRaises(OSError):
            self.fetch(b"changed", fingerprint="0" * 64)
        self.assertEqual(self.left, [], "nothing is left behind")

    def test_stays_inside_its_folder(self):
        with self.assertRaises(OSError):
            self.fetch(b"data", name="../outside.bin")


if __name__ == "__main__":
    unittest.main()
