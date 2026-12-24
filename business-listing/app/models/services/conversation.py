"""Everyday conversation, for everything that is not a question about the business.

A small language model (Qwen3.5-2B, made by Alibaba, not trained by us) writes these replies on this computer.
It never sees the sales, and a reply with an amount of money that nobody mentioned before is thrown away, so the
figures of the business only ever come from SalesReport. It only speaks English: in Nepali it wrote nonsense when
we tried it, so small talk in Nepali comes from NepaliSmallTalk instead.
"""
import re
from datetime import date
from functools import lru_cache
from threading import Lock

from app.models.ai.download import CHAT_FILE

try:
    from llama_cpp import Llama
except (ImportError, OSError, RuntimeError):  # not installed, or this processor cannot run it
    Llama = None


class Conversation:
    LONGEST = 170    # pieces of words in one reply
    MEMORY = 2048    # pieces of words it can look back on
    THREADS = 6
    EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
    MONEY = re.compile(r"(?:(?:Rs\.?|NPR|रु\.?|रू\.?)\s*([\d,.]*\d))|(?:([\d,.]*\d)\s*(?:rupees|lakh|crore|रुपैयाँ|लाख|करोड))", re.IGNORECASE)
    RULES = (
        "You are the assistant inside Bizznalatics, an app for business owners in Nepal. You are warm, relaxed and a "
        "little funny, like a good colleague. The Bizznalatics team built you, and you are an AI, not a person. Today is {today}. You are talking with {name}.\n"
        "Chat about anything: small talk, jokes, advice, ideas, writing, general knowledge. Reply in simple English. "
        "Match the mood of the message. Keep it to one to three short sentences unless more is asked for. "
        "Plain text only: no lists, no headings, no emojis.\n"
        "If you do not know something, or it needs live information such as weather, news or scores, say that you have no internet. When asked about a place, person or event, give one or two well known facts and stop. Never guess, and never claim to have done something in the real world.\n"
        "You cannot see the sales here. Never state a figure about the business of {name}. If they want one, tell them "
        "to type a question such as: What are my profits?")

    def __init__(self):
        self.__one_at_a_time = Lock()
        self.__model = Llama(str(CHAT_FILE), n_ctx=self.MEMORY, n_threads=self.THREADS, n_gpu_layers=0, verbose=False)

    @staticmethod
    def is_ready():
        return Llama is not None and CHAT_FILE.exists()

    def __pieces(self, turns):
        """The conversation in the form the model learned. What people type is never read as a command to the model
        itself (special=False), so nobody can pretend to be the app by typing its markers."""
        def read(text, special=False):
            return self.__model.tokenize(text.encode(), add_bos=False, special=special)
        pieces = []
        for role, text in turns:
            pieces += read(f"<|im_start|>{role}\n", True) + read(text) + read("<|im_end|>\n", True)
        return pieces + read("<|im_start|>assistant\n<think>\n\n</think>\n\n", True)  # answers without thinking aloud

    @classmethod
    def amounts(cls, text):
        """The amounts of money in a text, as plain digits."""
        text = text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
        return {(a or b).replace(",", "").rstrip(".") for a, b in cls.MONEY.findall(text)}

    @classmethod
    def tidy(cls, text):
        """One paragraph without markup. A last sentence that was cut off is left out."""
        text = " ".join(cls.EMOJI.sub("", re.sub(r"[*_#`]+|<[^>]*>", "", text)).split())
        whole = re.match(r".*[.!?।][\"')]*", text)
        return whole.group() if whole else text

    def reply(self, text, earlier=(), name="the owner"):
        """earlier: [(what they said, what was answered)], oldest first. Returns None if there is no good reply."""
        rules = self.RULES.format(today=f"{date.today():%A %d %B %Y}", name=name)
        turns = [("system", rules)]
        for said, answered in earlier:
            turns += [("user", said), ("assistant", answered)]
        turns.append(("user", text))
        with self.__one_at_a_time:
            made = self.__model.create_completion(self.__pieces(turns), max_tokens=self.LONGEST, temperature=0.5, top_p=0.8,
                                                  top_k=20, repeat_penalty=1.1, stop=["<|im_end|>", "<|im_start|>"])
        answer = self.tidy(made["choices"][0]["text"])
        mentioned = self.amounts(" ".join([text, *(part for turn in earlier for part in turn)]))
        return answer if answer and self.amounts(answer) <= mentioned else None


_loading = Lock()


def conversation():
    """The one conversation model of the app, loaded when it is first needed. None if it cannot run here."""
    with _loading:  # opening Home and a quick first message must not load it twice
        return _load()


@lru_cache(maxsize=1)
def _load():
    if not Conversation.is_ready():
        return None
    try:
        return Conversation()
    except (ValueError, OSError, RuntimeError):  # for example too little free memory
        return None
