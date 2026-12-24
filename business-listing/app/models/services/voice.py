"""Listens to and speaks Nepali, and listens to English. Every step runs on this computer.

English replies are read out by the voice that is built into the owner's computer (static/JS/voice.js).
"""
import io
import re
import wave
from functools import cached_property, lru_cache
from threading import Lock

import numpy as np

from app.models.ai.download import HEAR_ENGLISH, HEAR_NEPALI, SPEAK_NEPALI

try:
    import sherpa_onnx
except ImportError:
    sherpa_onnx = None


class Voice:
    RATE = 16000        # samples a second the browser sends
    LONGEST = 15        # seconds of speech in one question
    SPEAKER = 0
    THREADS = 4
    LANGUAGES = ("en", "ne")

    # How the English listener writes names it has never met, and what was really said
    MEANT = ((r"\b(?:e[- ]?se[wv]a|isew?a|isua?|easy ?wa|e[- ]?server)\b", "eSewa"),
             (r"\b(?:k?h?alti|calt[yi]e?|kald[iy]|kalt[iy]|call ?tea|cult[iy])\b", "Khalti"),
             (r"\b(?:phone ?pay|fone ?pay|phone ?pe)\b", "Fonepay"), (r"\btik ?(?:talk|tock|tok)\b", "TikTok"),
             (r"\bprophet(s?)\b", r"profit\1"), (r"\bre-?stalk\b", "restock"))

    def __init__(self):
        self.__one_at_a_time = Lock()

    @staticmethod
    def is_ready():
        """True when the program that runs the models and all their files are on this computer."""
        return sherpa_onnx is not None and all((folder / name).exists() for folder, name in (
            (HEAR_NEPALI, "model.int8.onnx"), (HEAR_ENGLISH, "base.en-decoder.int8.onnx"),
            (SPEAK_NEPALI, "ne_NP-google-medium.onnx")))

    # ---------- models: each is loaded the first time it is needed ----------
    @staticmethod
    def __labelled(file):
        """The Nepali file lacks the notes that sherpa-onnx wants (what kind of model it is), so a copy gets them.
        In an ONNX file a note is field 14, and notes may simply be added at the end."""
        copy = file.with_name("labelled.onnx")
        if not copy.exists():
            def size(number):
                return bytes([number]) if number < 128 else bytes([number & 127 | 128]) + size(number >> 7)

            def field(number, data):
                return bytes([number << 3 | 2]) + size(len(data)) + data
            notes = {"model_type": "EncDecCTCModelBPE", "vocab_size": "256", "normalize_type": "per_feature",
                     "subsampling_factor": "4", "version": "1", "model_author": "ai4bharat"}
            copy.write_bytes(file.read_bytes() + b"".join(
                field(14, field(1, key.encode()) + field(2, value.encode())) for key, value in notes.items()))
        return str(copy)

    @cached_property
    def __nepali_ears(self):
        return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
            model=self.__labelled(HEAR_NEPALI / "model.int8.onnx"), tokens=str(HEAR_NEPALI / "vocab.txt"),
            num_threads=self.THREADS)

    @cached_property
    def __english_ears(self):
        return sherpa_onnx.OfflineRecognizer.from_whisper(
            encoder=str(HEAR_ENGLISH / "base.en-encoder.int8.onnx"), decoder=str(HEAR_ENGLISH / "base.en-decoder.int8.onnx"),
            tokens=str(HEAR_ENGLISH / "base.en-tokens.txt"), num_threads=self.THREADS)

    @cached_property
    def __mouth(self):
        settings = sherpa_onnx.OfflineTtsModelConfig(num_threads=self.THREADS, vits=sherpa_onnx.OfflineTtsVitsModelConfig(
            model=str(SPEAK_NEPALI / "ne_NP-google-medium.onnx"), tokens=str(SPEAK_NEPALI / "tokens.txt"),
            data_dir=str(SPEAK_NEPALI / "espeak-ng-data")))
        return sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=settings))

    def warm_up(self, language):
        """Loads the models that one language needs."""
        with self.__one_at_a_time:
            _ = (self.__nepali_ears, self.__mouth) if language == "ne" else self.__english_ears

    # ---------- listening and speaking ----------
    def hear(self, samples, language, rate=RATE):
        """What was said. samples are numbers from -1 to 1."""
        with self.__one_at_a_time:
            ears = self.__nepali_ears if language == "ne" else self.__english_ears
            stream = ears.create_stream()
            stream.accept_waveform(rate, samples)
            ears.decode_stream(stream)
            text = stream.result.text
        text = re.sub(r"\[.*?\]|\(.*?\)", "", text)  # Whisper writes [MUSIC] or (sighs) for noises
        if language == "en":
            for sounds, meant in self.MEANT:
                text = re.sub(sounds, meant, text, flags=re.IGNORECASE)
        words = text.split()
        if len(words) >= 8 and len(set(words)) <= len(words) / 4:
            return ""  # when a recording is broken, the English model writes one word again and again
        return text.strip()

    def say(self, text, speaker=SPEAKER):
        """(samples, samples a second) of a Nepali voice reading the text."""
        with self.__one_at_a_time:
            audio = self.__mouth.generate(text, sid=speaker, speed=1.0)
        return np.array(audio.samples, dtype=np.float32), audio.sample_rate

    def say_wav(self, text):
        samples, rate = self.say(text)
        file = io.BytesIO()
        with wave.open(file, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(rate)
            out.writeframes((samples.clip(-1, 1) * 32767).astype("<i2").tobytes())
        return file.getvalue()


@lru_cache(maxsize=1)
def voice():
    return Voice() if Voice.is_ready() else None
