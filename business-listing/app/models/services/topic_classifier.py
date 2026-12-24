import re
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np

CLASSIFIER_FILE = Path(__file__).parent.parent / "ai" / "topics.npz"
PIECES = 4096


def letter_pieces(text):
    """Counts the pieces of 2 to 4 letters in each word. A word that is one letter off still shares most pieces."""
    found = np.zeros(PIECES, np.float32)
    for word in re.findall(r"[^\s?.,!।|]+", text.lower()):
        word = f" {word} "
        for size in (2, 3, 4):
            for i in range(len(word) - size + 1):
                found[zlib.crc32(word[i:i + size].encode()) % PIECES] += 1
    return found / max(float(np.linalg.norm(found)), 1e-6)


class TopicClassifier:
    """How likely each topic is for a question. Trained by us with app/models/ai/train.py."""

    def __init__(self, model=None, file=CLASSIFIER_FILE):
        with np.load(file) as saved:
            self.__topics = [str(name) for name in saved["topics"]]
            self.__tables = {"en": saved["english"].astype(np.float32), "ne": saved["nepali"].astype(np.float32)}
        self.__model = model  # the Hugging Face model, needed for English only

    def likely(self, text, language):
        """{topic name: chance from 0 to 1}, or nothing when the model for the language is missing."""
        if language == "en" and self.__model is None:
            return {}
        numbers = letter_pieces(text) if language == "ne" else self.__model.meaning(text)
        table = self.__tables[language]
        scores = numbers @ table[:-1] + table[-1]
        chance = np.exp(scores - scores.max())
        return dict(zip(self.__topics, (chance / chance.sum()).tolist()))


@lru_cache(maxsize=1)
def topic_classifier():
    from app.models.services.meaning_model import meaning_model
    return TopicClassifier(meaning_model())
