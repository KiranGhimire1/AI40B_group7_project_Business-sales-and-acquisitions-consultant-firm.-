"""Runs the Hugging Face language model all-MiniLM-L6-v2 (Apache 2.0) with numpy.

It turns a sentence into 384 numbers. Sentences that mean the same get nearly the same numbers, even with
different words. It cannot write text, so it cannot make up an answer. Nothing leaves this computer.
"""
import math
import re
import unicodedata
from functools import lru_cache

import numpy as np

from app.models.ai.download import MEANING_FILE, MEANING_WORDS
from app.models.services.model_file import read_tables


class MeaningModel:
    LAYERS, HEADS = 6, 12
    LONGEST = 128  # word pieces

    def __init__(self, file=MEANING_FILE, words=MEANING_WORDS):
        self.__weights = read_tables(file)
        self.__ids = {word: i for i, word in enumerate(words.read_text(encoding="utf-8").splitlines())}

    # ---------- words to numbers ----------
    def __pieces(self, word):
        """Splits a word the model does not know into parts it does: 'restocking' is 'rest', '##ock', '##ing'."""
        found, start = [], 0
        while start < len(word):
            for end in range(len(word), start, -1):
                piece = ("##" if start else "") + word[start:end]
                if piece in self.__ids:
                    found.append(self.__ids[piece])
                    start = end
                    break
            else:
                return [self.__ids["[UNK]"]]
        return found

    def __tokens(self, text):
        plain = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")
        ids = [i for word in re.findall(r"\w+|[^\w\s]", plain.replace("_", " _ ")) for i in self.__pieces(word)]
        return [self.__ids["[CLS]"], *ids[:self.LONGEST - 2], self.__ids["[SEP]"]]

    # ---------- the network (BERT) ----------
    def __linear(self, x, name):
        return x @ self.__weights[f"{name}.weight"].T + self.__weights[f"{name}.bias"]

    def __norm(self, x, name):
        x = x - x.mean(-1, keepdims=True)
        x = x / np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-12)
        return x * self.__weights[f"{name}.weight"] + self.__weights[f"{name}.bias"]

    @staticmethod
    def __gelu(x):
        """x times the normal curve's running total, with a formula for it that is right to 7 decimals."""
        z = np.abs(x) / math.sqrt(2)
        t = 1 / (1 + 0.3275911 * z)
        total = 1 - t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * np.exp(-z * z)
        return x * (1 + np.sign(x) * total) / 2

    def __attention(self, x, name):
        def split(part):
            return self.__linear(x, f"{name}.self.{part}").reshape(len(x), self.HEADS, -1).swapaxes(0, 1)
        q, k, v = split("query"), split("key"), split("value")
        scores = q @ k.swapaxes(1, 2) / math.sqrt(q.shape[-1])
        share = np.exp(scores - scores.max(-1, keepdims=True))
        share /= share.sum(-1, keepdims=True)
        return self.__linear((share @ v).swapaxes(0, 1).reshape(len(x), -1), f"{name}.output.dense")

    def __encode(self, text):
        ids = self.__tokens(text)
        x = (self.__weights["embeddings.word_embeddings.weight"][ids]
             + self.__weights["embeddings.position_embeddings.weight"][:len(ids)]
             + self.__weights["embeddings.token_type_embeddings.weight"][0])
        x = self.__norm(x, "embeddings.LayerNorm")
        for i in range(self.LAYERS):
            name = f"encoder.layer.{i}"
            x = self.__norm(x + self.__attention(x, f"{name}.attention"), f"{name}.attention.output.LayerNorm")
            hidden = self.__gelu(self.__linear(x, f"{name}.intermediate.dense"))
            x = self.__norm(x + self.__linear(hidden, f"{name}.output.dense"), f"{name}.output.LayerNorm")
        meaning = x.mean(0)
        return meaning / np.linalg.norm(meaning)

    @lru_cache(maxsize=2000)
    def meaning(self, text):
        return self.__encode(text)


@lru_cache(maxsize=1)
def meaning_model():
    """The model, or None when its files are not on this computer."""
    try:
        return MeaningModel()
    except OSError:
        return None
