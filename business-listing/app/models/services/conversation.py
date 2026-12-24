"""Everyday conversation, for everything that is not a question about the business.

A language model (Qwen3.5, made by Alibaba, not trained by us) writes these replies on this computer. Every
computer with 8 GB of memory runs the 4B version, on its graphics card if that has room. Others run the smaller 2B one.
It never sees the sales, and a reply with an amount of money that nobody mentioned before is thrown away, so the
figures of the business only ever come from SalesReport. It writes poor Nepali, so Translator
turns a Nepali message into English for it and its reply into Nepali.
"""
import os
import random
import re
from datetime import datetime
from difflib import SequenceMatcher
from functools import lru_cache
from threading import Lock

from app.models.ai.download import BIG_CHAT_FILE, BIG_CHAT_MEMORY, CHAT_FILE
from app.models.ai.graphics_card import GraphicsCard
from app.models.services.translator import NEPALI_LETTERS, translator

try:
    from llama_cpp import Llama
except (ImportError, OSError, RuntimeError):  # not installed, or this processor cannot run it
    Llama = None


class Conversation:
    LONGEST = 300    # pieces of words in one reply
    MEMORY = 4096    # pieces of words it can look back on
    AT_ONCE = 128    # pieces of words read in one go. More is a little faster, but needs much more memory
    THREADS = max(1, min(8, (os.cpu_count() or 4) // 2))  # most processors count every core twice
    ON_CARD = {BIG_CHAT_FILE: 3_100_000_000, CHAT_FILE: 2_000_000_000}  # bytes a graphics card must have free
    SAME = 0.85      # how alike two replies must be to count as a repeat
    TRIES = 3
    EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
    MONEY = re.compile(r"(?:(?:Rs\.?|NPR|रु\.?|रू\.?)\s*([\d,.]*\d))|(?:([\d,.]*\d)\s*(?:rupees|lakh|crore|रुपैयाँ|लाख|करोड))", re.IGNORECASE)
    ABOUT_TIME = re.compile(r"\b(?:date|time is|the time|what day|which day|day is|what year|which year|what month|days? (?:until|left|to))\b", re.IGNORECASE)
    RULES = (
        "You are the assistant inside Bizznalatics, an app for business owners in Nepal. You are warm, relaxed and a "
        "little funny, like a good colleague. The Bizznalatics team built you, and you are an AI, not a person. You are talking with {name}.\n"
        "Chat about anything: small talk, jokes, advice, ideas, writing, sums, general knowledge. Reply in simple English. "
        "Match the mood of the message. Answer the newest message itself, using what was said before, and do what it asks: "
        "asked for a joke, tell the whole joke at once, setup and ending, about that subject; asked for a message, write the message. "
        "Asked to roast someone, do it: two or three witty, exaggerated lines about how they behave, like a comedian among friends, "
        "without a lecture. Leave out looks, family, religion, caste, gender, illness, swearing and threats. Never repeat an earlier reply. "
        "Call people he, she or they exactly as {name} does: if {name} says him, write he and him. "
        "I, me and my in a message mean {name}, so speak to {name} as you, also in a roast. "
        "Keep it to one to three short sentences unless more is asked for. "
        "Plain text only: no lists, no headings, no emojis.\n"
        "Only for live information such as weather, news or scores, say that you have no internet. Jokes, ideas and writing you make up yourself. To a question about a fact, give only the answer that was asked for, in one plain sentence, with no extra details, comparisons or jokes. If you are not sure, say so. Use metres and kilometres. Good to know: Nepal borders only India and China, not Bhutan. Laxmi Prasad Devkota wrote Muna Madan. 1.6 Nepali rupees are 1 Indian rupee. Never claim to have done something in the real world.\n"
        "You cannot see the sales here. Never state a figure about the business of {name}. If they want one, tell them "
        "to type a question such as: What are my profits?")

    def __init__(self):
        self.__one_at_a_time = Lock()
        self.__rules_read = self.__after_rules = None
        for file, on_card in self.__choices(GraphicsCard.free_memory(), GraphicsCard.computer_memory()):
            try:
                self.__model = Llama(str(file), n_ctx=self.MEMORY, n_ubatch=self.AT_ONCE, n_threads=self.THREADS, n_threads_batch=self.THREADS,
                                     n_gpu_layers=-1 if on_card else 0, offload_kqv=on_card, op_offload=on_card, verbose=False)
                break
            except (ValueError, OSError, RuntimeError):  # for example, another program just took the memory of the card
                continue
        else:
            raise RuntimeError("No conversation model could be loaded")

    @classmethod
    def __choices(cls, card, computer):
        """[(model, runs on the graphics card)], best first. card: bytes free on it. computer: bytes of memory in all."""
        files = [file for file in (BIG_CHAT_FILE, CHAT_FILE) if file.exists()]
        if computer < BIG_CHAT_MEMORY and CHAT_FILE in files:
            files = [CHAT_FILE]
        return [(file, on_card) for file in files for on_card in (True, False) if not on_card or card >= cls.ON_CARD[file]]

    @staticmethod
    def is_ready():
        return Llama is not None and (BIG_CHAT_FILE.exists() or CHAT_FILE.exists())

    def __pieces(self, turns):
        """The conversation in the form the model learned. What people type is never read as a command to the model
        itself (special=False), so nobody can pretend to be the app by typing its markers."""
        def read(text, special=False):
            return self.__model.tokenize(text.encode(), add_bos=False, special=special)
        pieces = []
        for role, text in turns:
            pieces += read(f"<|im_start|>{role}\n", True) + read(text) + read("<|im_end|>\n", True)
        return pieces if len(turns) == 1 else pieces + read("<|im_start|>assistant\n<think>\n\n</think>\n\n", True)  # answers without thinking aloud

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

    @classmethod
    def __rules_for(cls, name):
        return cls.RULES.format(name=name)

    @classmethod
    def __with_notes(cls, text, typed, in_nepali):
        """The message with what the model needs to know about it. The date is only told when it matters, because the
        model kept bringing it up."""
        notes = [f"typed in Nepali as: {typed}"] if typed else []
        notes += ["write your reply in English only, in short plain sentences without wordplay or idioms, because the app translates it into Nepali"] if in_nepali else []
        notes += [f"the clock of this computer says it is {datetime.now():%A %d %B %Y, %H:%M}, so answer with that"] if cls.ABOUT_TIME.search(text) else []
        return f"{text}\n({'; '.join(notes)})" if notes else text

    def get_ready(self, name):
        """Reads the rules for this person in advance, so their first message is not slow."""
        with self.__one_at_a_time:
            self.__start_after(self.__pieces([("system", self.__rules_for(name))]))

    def reply(self, text, earlier=(), name="the owner", typed="", in_nepali=False):
        """earlier: [(what they said, what was answered)], oldest first. typed: the message before it was translated.
        in_nepali: whether the reply will be translated. Returns None if there is no good reply."""
        rules = self.__rules_for(name)
        earlier = list(earlier)
        with self.__one_at_a_time:
            pieces = self.__fitting(rules, self.__with_notes(text, typed, in_nepali), earlier)
            for attempt in range(self.TRIES):
                self.__start_after(self.__pieces([("system", rules)]))
                made = self.__model.create_completion(pieces, max_tokens=self.LONGEST, temperature=0.5 + 0.25 * attempt, top_p=0.9,
                                                      top_k=30, repeat_penalty=1.05, seed=random.randrange(2 ** 31), stop=["<|im_end|>", "<|im_start|>"])["choices"][0]
                answer = self.tidy(made["text"], made["finish_reason"] == "length")
                if in_nepali and NEPALI_LETTERS.search(answer):
                    answer = ""  # it tried Nepali itself, which it does badly
                if answer and not self.repeats(answer, earlier):
                    break
        return answer if answer and not self.makes_up_money(answer, text, earlier) else None

    def __start_after(self, rules):
        """Puts the model back to where it had just read the rules, so it only has to read what is new. Reading them
        again for every message took a computer without a graphics card 10 seconds."""
        if rules == self.__rules_read:
            self.__model.load_state(self.__after_rules)
            return
        self.__model.reset()
        self.__model.eval(rules)
        self.__after_rules, self.__rules_read = self.__model.save_state(), rules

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


def get_conversation_ready(name):
    """Loads the model and lets it read the rules for this person. Runs in the background when Home opens."""
    translator()
    talk = conversation()
    if talk:
        talk.get_ready(name)
