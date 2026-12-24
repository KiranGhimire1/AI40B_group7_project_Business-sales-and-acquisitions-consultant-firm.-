"""Everyday conversation, for everything that is not a question about the business.

A language model (Qwen3.5, made by Alibaba, not trained by us) writes these replies on this computer. A graphics
card with enough free memory runs the 4B version, any other computer the smaller 2B one.
It never sees the sales, and a reply with an amount of money that nobody mentioned before is thrown away, so the
figures of the business only ever come from SalesReport. It only speaks English: in Nepali it wrote nonsense when
we tried it, so small talk in Nepali comes from NepaliSmallTalk instead.
"""
import random
import re
from datetime import date
from difflib import SequenceMatcher
from functools import lru_cache
from threading import Lock

from app.models.ai.download import BIG_CHAT_FILE, BIG_CHAT_MEMORY, CHAT_FILE
from app.models.ai.graphics_card import GraphicsCard

try:
    from llama_cpp import Llama
except (ImportError, OSError, RuntimeError):  # not installed, or this processor cannot run it
    Llama = None


class Conversation:
    LONGEST = 300    # pieces of words in one reply
    MEMORY = 4096    # pieces of words it can look back on
    AT_ONCE = 128    # pieces of words read in one go. More is a little faster, but needs much more memory
    THREADS = 6
    SMALL_MEMORY = 2_000_000_000  # bytes a graphics card must have free for the small model
    SAME = 0.85      # how alike two replies must be to count as a repeat
    TRIES = 3
    EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
    MONEY = re.compile(r"(?:(?:Rs\.?|NPR|रु\.?|रू\.?)\s*([\d,.]*\d))|(?:([\d,.]*\d)\s*(?:rupees|lakh|crore|रुपैयाँ|लाख|करोड))", re.IGNORECASE)
    RULES = (
        "You are the assistant inside Bizznalatics, an app for business owners in Nepal. You are warm, relaxed and a "
        "little funny, like a good colleague. The Bizznalatics team built you, and you are an AI, not a person. Today is {today}. You are talking with {name}.\n"
        "Chat about anything: small talk, jokes, advice, ideas, writing, sums, general knowledge. Reply in simple English. "
        "Match the mood of the message. Answer the newest message itself, using what was said before, and do what it asks: "
        "asked for a joke, tell the whole joke at once, setup and ending, about that subject; asked for a message, write the message. "
        "Cheeky teasing is fine, cruelty is not. Never repeat an earlier reply. "
        "Keep it to one to three short sentences unless more is asked for. "
        "Plain text only: no lists, no headings, no emojis.\n"
        "Only for live information such as weather, news or scores, say that you have no internet. Jokes, ideas and writing you make up yourself. To a question about a fact, give only the answer that was asked for, in one plain sentence, with no extra details, comparisons or jokes. If you are not sure, say so. Use metres and kilometres. Never claim to have done something in the real world.\n"
        "You cannot see the sales here. Never state a figure about the business of {name}. If they want one, tell them "
        "to type a question such as: What are my profits?")

    def __init__(self):
        self.__one_at_a_time = Lock()
        for file, on_card in self.__choices(GraphicsCard.free_memory()):
            try:
                self.__model = Llama(str(file), n_ctx=self.MEMORY, n_ubatch=self.AT_ONCE, n_threads=self.THREADS,
                                     n_gpu_layers=-1 if on_card else 0, offload_kqv=on_card, op_offload=on_card, verbose=False)
                break
            except (ValueError, OSError, RuntimeError):  # for example, another program just took the memory of the card
                continue
        else:
            raise RuntimeError("No conversation model could be loaded")

    @classmethod
    def __choices(cls, free):
        """[(model, runs on the graphics card)], best first, for a card with this many bytes free."""
        choices = [(BIG_CHAT_FILE, True)] if free >= BIG_CHAT_MEMORY else []
        choices += [(CHAT_FILE, True)] if free >= cls.SMALL_MEMORY else []
        return [(file, on_card) for file, on_card in (*choices, (CHAT_FILE, False)) if file.exists()]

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
    def makes_up_money(cls, answer, text, earlier=()):
        """Whether a reply names an amount that nobody mentioned. A message with two numbers in it is a sum to work out."""
        if len(re.findall(r"\d[\d,.]*", text)) >= 2:
            return False
        return not cls.amounts(answer) <= cls.amounts(" ".join([text, *(part for turn in earlier for part in turn)]))

    @classmethod
    def repeats(cls, answer, earlier):
        """Whether a reply is nearly the same as one that was already given."""
        return any(SequenceMatcher(None, answer.lower(), old.lower(), autojunk=False).ratio() >= cls.SAME for _, old in earlier)

    @classmethod
    def tidy(cls, text, cut_off=True):
        """One paragraph without markup. A last sentence that was cut off is left out."""
        text = " ".join(cls.EMOJI.sub("", re.sub(r"[*_#`]+|<[^>]*>", "", text)).split())
        whole = cut_off and re.match(r".*[.!?।][\"')]*", text)
        return whole.group() if whole else text

    def reply(self, text, earlier=(), name="the owner"):
        """earlier: [(what they said, what was answered)], oldest first. Returns None if there is no good reply."""
        rules = self.RULES.format(today=f"{date.today():%A %d %B %Y}", name=name)
        earlier = list(earlier)
        with self.__one_at_a_time:
            pieces = self.__fitting(rules, text, earlier)
            for attempt in range(self.TRIES):
                made = self.__model.create_completion(pieces, max_tokens=self.LONGEST, temperature=0.5 + 0.25 * attempt, top_p=0.9,
                                                      top_k=30, repeat_penalty=1.05, seed=random.randrange(2 ** 31), stop=["<|im_end|>", "<|im_start|>"])["choices"][0]
                answer = self.tidy(made["text"], made["finish_reason"] == "length")
                if answer and not self.repeats(answer, earlier):
                    break
        return answer if answer and not self.makes_up_money(answer, text, earlier) else None

    def __fitting(self, rules, text, earlier):
        """The conversation in pieces. The oldest turns are left out if it is too long to look back on."""
        while True:
            turns = [("system", rules)]
            for said, answered in earlier:
                turns += [("user", said), ("assistant", answered)]
            pieces = self.__pieces([*turns, ("user", text)])
            if not earlier or len(pieces) <= self.MEMORY - self.LONGEST:
                return pieces
            earlier = earlier[1:]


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
        talk = Conversation()
        talk.reply("Hello")  # the first reply on a graphics card can take a minute, so it is not left to the owner
        return talk
    except (ValueError, OSError, RuntimeError):  # for example too little free memory
        return None
