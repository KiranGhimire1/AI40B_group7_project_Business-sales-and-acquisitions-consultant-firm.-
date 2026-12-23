import io
import wave
from threading import Thread

import numpy as np
from flask import Response, g, request

from controllers.base_controller import BaseController
from services import RateLimiter
from services.voice import Voice, voice


class VoiceController(BaseController):
    """The microphone on Home. Recordings are turned into text on this computer and are never saved."""

    NAME = "voice"
    LONGEST_REPLY = 600  # characters

    def __init__(self):
        self.__limiter = RateLimiter(60, 60)
        super().__init__()

    def _register_routes(self):
        self._route("/api/voice/wake", "wake", self._login_required(self.wake), ("POST",))
        self._route("/api/voice/hear", "hear", self._login_required(self.hear), ("POST",))
        self._route("/api/voice/say", "say", self._login_required(self.say), ("POST",))

    def __problem(self):
        """Checks every voice request. Returns the reply to send when something is wrong."""
        self._verify_csrf()
        if voice() is None:
            return self._fail(message="The voice files are not on this computer. Run: python -m ai_models.download", status=503)
        if self.__limiter.is_blocked(g.user.id):
            return self._fail(message="That is a lot of recordings. Please wait a minute.", status=429)
        self.__limiter.record(g.user.id)
        return None

    @staticmethod
    def __language():
        language = request.args.get("language")
        return language if language in Voice.LANGUAGES else "en"

    @staticmethod
    def __samples(data):
        """The sound in a WAV file as numbers from -1 to 1. Raises ValueError unless it is what our page records."""
        try:
            with wave.open(io.BytesIO(data)) as file:
                if (file.getnchannels(), file.getsampwidth(), file.getframerate()) != (1, 2, Voice.RATE):
                    raise ValueError("wrong kind of recording")
                sound = file.readframes(Voice.RATE * Voice.LONGEST)
        except (wave.Error, EOFError) as error:
            raise ValueError("not a recording") from error
        return np.frombuffer(sound[:len(sound) // 2 * 2], "<i2").astype(np.float32) / 32768

    def wake(self):
        """Called when the microphone is pressed, so the models load while the owner is still speaking."""
        problem = self.__problem()
        if problem is None:
            Thread(target=voice().warm_up, args=(self.__language(),), daemon=True).start()
        return problem or self._ok()

    def hear(self):
        problem = self.__problem()
        if problem:
            return problem
        try:
            samples = self.__samples(request.get_data())
        except ValueError:
            return self._fail(message="That recording could not be read. Please try again.")
        text = voice().hear(samples, self.__language()) if len(samples) > Voice.RATE * 0.3 else ""
        return self._ok(text=text) if text else self._fail(message="I did not catch that. Please try again.", status=422)

    def say(self):
        """Reads a Nepali reply out. English replies are spoken by the browser."""
        problem = self.__problem()
        if problem:
            return problem
        text = self._input().get("text", "").strip()
        if not 1 <= len(text) <= self.LONGEST_REPLY:
            return self._fail(message="There is nothing to read out.")
        return Response(voice().say_wav(text), mimetype="audio/wav")
