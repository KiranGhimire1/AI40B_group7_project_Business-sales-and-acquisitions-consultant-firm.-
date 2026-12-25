"""Translates between Nepali and English on this computer, so the assistant can chat in Nepali.

The conversation model thinks well in English but writes poor Nepali. IndicTrans2, made by AI4Bharat in India for
exactly this, translates what the owner typed into English and the reply back into Nepali.
"""
import re
from collections import OrderedDict
from functools import lru_cache
from threading import Lock

from app.models.ai.download import MEANING_WORDS, TO_ENGLISH, TO_NEPALI

try:
    import ctranslate2
    import sentencepiece
except (ImportError, OSError):  # not installed, or this computer cannot run it
    ctranslate2 = None

NEPALI_LETTERS = re.compile(r"[\u0900-\u097f]")


class RomanNepali:
    """Nepali typed in English letters, such as "malai bhok lagyo". Common words come from a list, because people spell
    them in many ways. Other words are turned into Nepali letters one sound at a time, and English words stay."""

    WORDS = {spelling: word for word, spellings in {
        "म": "ma", "मलाई": "malai", "मेरो": "mero", "मैले": "maile", "मसँग": "masanga masang", "हामी": "hami", "हाम्रो": "hamro",
        "तिमी": "timi", "तिमीलाई": "timilai", "तिम्रो": "timro", "तिमीले": "timile", "तपाईं": "tapai tapaai", "तपाईंको": "tapaiko",
        "तपाईंलाई": "tapailai", "ऊ": "u", "उसले": "usle", "उसलाई": "uslai", "उसको": "usko", "उनी": "uni", "उनलाई": "unlai",
        "यो": "yo", "त्यो": "tyo", "यहाँ": "yaha yahan", "त्यहाँ": "tyaha tyahan", "को": "ko", "का": "ka", "की": "ki", "ले": "le",
        "लाई": "lai", "मा": "maa", "बाट": "bata", "सँग": "sanga sang sita", "र": "ra", "अनि": "ani", "तर": "tara", "पनि": "pani",
        "नि": "ni", "न": "na", "त": "ta", "के": "k ke", "किन": "kina", "कसरी": "kasari", "कस्तो": "kasto", "कति": "kati", "कहाँ": "kaha kahan",
        "कहिले": "kahile", "कुन": "kun", "कसले": "kasle", "कसलाई": "kaslai", "छ": "cha chha", "छु": "chu chhu", "छौ": "chau chhau",
        "छन्": "chan chhan", "छैन": "chaina chhaina xaina", "हो": "ho", "होइन": "hoina", "हुन्": "hun", "हुन्छ": "huncha hunchha hunxa",
        "हुँदैन": "hudaina hundaina", "भयो": "bhayo vayo", "भएन": "bhayena vayena", "थियो": "thiyo", "गर": "gara gar", "गरौं": "garum garau garaun",
        "गर्ने": "garne", "गर्न": "garna", "गर्छ": "garcha garchha", "गर्छु": "garchu garchhu", "गर्यो": "garyo", "गर्दै": "gardai gardei",
        "गर्नु": "garnu", "गरेको": "gareko", "भन": "bhana vana", "भन्नु": "bhannu", "भनेको": "bhaneko vaneko", "भन्यो": "bhanyo",
        "देऊ": "deu dinus deuna", "दिने": "dine", "दिन": "din", "सुनाऊ": "sunau sunaau", "लेख": "lekha", "लेखिदेऊ": "lekhideu lekhdeu", "जाने": "jane jaane",
        "जान्छु": "janchu", "आउँछ": "aaucha auncha aauncha", "आयो": "aayo ayo", "गयो": "gayo", "खाने": "khane", "खाऊँ": "khau khaum", "खायौ": "khayau",
        "खाना": "khana", "भात": "bhat", "पानी": "paani", "पर्छ": "parcha parchha parxa", "बस्ने": "basne", "पाएँ": "paye", "सक्छ": "sakcha sakchha",
        "सक्छु": "sakchu", "सक्दिन": "sakdina", "थाहा": "thaha tha", "लाग्यो": "lagyo", "लाग्छ": "lagcha lagchha", "लाग्दैन": "lagdaina laagdaina",
        "लागेन": "lagena", "मन": "man mann", "माया": "maya", "पर्यो": "paryo", "पढाइ": "padhai", "पढ्न": "padhna", "काम": "kaam kam",
        "आज": "aaja aja", "हिजो": "hijo", "भोलि": "bholi voli", "अहिले": "ahile aile", "अब": "aba", "सधैं": "sadhai", "धेरै": "dherai", "थोरै": "thorai",
        "राम्रो": "ramro raamro", "नराम्रो": "naramro", "ठूलो": "thulo", "सानो": "sano", "नयाँ": "naya", "छिटो": "chito chhito", "ढिलो": "dhilo",
        "मान्छे": "manche manchhe", "साथी": "sathi saathi", "भाइ": "bhai", "दाइ": "dai", "दिदी": "didi", "बहिनी": "bahini", "आमा": "aama ama",
        "बुबा": "babu buwa buba", "घर": "ghar", "पसल": "pasal", "ग्राहक": "grahak", "पैसा": "paisa", "सामान": "saman", "व्यापार": "byapar",
        "थाकेको": "thakeko", "दुखी": "dukhi", "खुसी": "khusi khushi", "रिस": "ris", "रिसाउँछ": "risaucha risauncha", "रिसाउँछन्": "risauchan risaunchan",
        "रिसाएको": "risayeko risaeko", "भोक": "bhok", "निद्रा": "nidra nindra", "सम्झाउने": "samjhaune", "बोल्न": "bolna", "छोड्यो": "chodyo chhodyo",
        "नाम": "naam", "एउटा": "euta auta", "अर्को": "arko", "सबै": "sabai", "केही": "kehi", "कोही": "kohi", "चुट्किला": "chutkila", "कथा": "katha",
        "यार": "yaar yar", "होला": "hola", "ठीक": "thik", "नेपाल": "nepal", "राजधानी": "rajdhani", "दशैं": "dashain dasain", "तिहार": "tihar",
        "मौसम": "mausam", "बिहे": "bihe", "केटी": "keti", "केटा": "keta", "गीत": "geet git", "मद्दत": "maddat", "चाहियो": "chahiyo",
        "मुनामदन": "munamadan", "हुनुहुन्छ": "hunuhuncha hunuhunchha", "जस्तो": "jasto", "भने": "bhane vane", "लागि": "lagi"}.items()
        for spelling in spellings.split()}
    ENDINGS = {"को", "का", "की", "ले", "लाई", "मा", "बाट", "सँग"}  # written together with the word before them
    BEFORE_I = {"", "आज", "हिजो", "भोलि", "अहिले", "अब", "अनि", "तर", "र", "किन", "यार"}  # "ma" after these is "I", after others "in"
    BEFORE_RAIN = r"\bpani(?= (?:par|khan|piu))"  # "pani" is "also", but water in "pani parcha"
    ALSO_ENGLISH = {"u", "k", "le", "man", "ta", "ho", "din", "tara", "dine", "ka", "ki", "na", "ma", "kun", "hun", "nepal", "tihar",
                    "dashain", "dasain", "gar", "uni", "sano", "maya", "dai", "naya", "git", "yar", "ko", "tha", "munamadan", "bata", "ris"}
    CONSONANTS = (("chh", "छ"), ("ksh", "क्ष"), ("gy", "ज्ञ"), ("kh", "ख"), ("gh", "घ"), ("ch", "च"), ("jh", "झ"), ("th", "थ"), ("dh", "ध"),
                  ("ph", "फ"), ("bh", "भ"), ("sh", "श"), ("k", "क"), ("g", "ग"), ("c", "क"), ("j", "ज"), ("t", "त"), ("d", "द"), ("n", "न"),
                  ("p", "प"), ("f", "फ"), ("b", "ब"), ("m", "म"), ("y", "य"), ("r", "र"), ("l", "ल"), ("w", "व"), ("v", "भ"), ("s", "स"),
                  ("h", "ह"), ("z", "ज"), ("q", "क"), ("x", "छ"))
    VOWELS = (("aau", "आउ", "ाउ"), ("aai", "आइ", "ाइ"), ("aa", "आ", "ा"), ("ai", "ऐ", "ै"), ("au", "औ", "ौ"), ("ee", "ई", "ी"),
              ("oo", "ऊ", "ू"), ("a", "अ", ""), ("i", "इ", "ि"), ("u", "उ", "ु"), ("e", "ए", "े"), ("o", "ओ", "ो"))

    @classmethod
    def is_it(cls, text):
        """Whether an English-letter message is Nepali: enough of its words are Nepali, and two cannot be English."""
        words = re.findall(r"[a-z]+", text.lower())
        known = [word for word in words if word in cls.WORDS]
        sure = [word for word in known if word not in cls.ALSO_ENGLISH]
        share = len(known) / max(len(words), 1)
        return share >= 0.4 and len(sure) >= 2 or share >= 0.8 and bool(sure) or share >= 0.7 and len(known) >= 4 or bool(sure) and len(words) <= 3

    @classmethod
    def to_letters(cls, text):
        letters = ""
        text = re.sub(cls.BEFORE_RAIN, "paani", re.sub(r"\bma s(?:anga|ang|ita)\b", "masanga", text.lower()))
        for word in re.findall(r"[a-z]+|[^a-z\s]+", text):
            before = re.split(r"[\s,.!?]", letters)[-1]
            word = cls.__word(word) if word.isalpha() else word
            if word == "म" and before not in cls.BEFORE_I:
                word = "मा"
            letters += word if word in cls.ENDINGS and before or not word[0].isalnum() else f" {word}"
        return letters.strip()

    @classmethod
    def __word(cls, word):
        if word in cls.WORDS:
            return cls.WORDS[word]
        return word if word in cls.__english() else cls.__spell(word)

    @staticmethod
    @lru_cache(maxsize=1)
    def __english():
        return frozenset(MEANING_WORDS.read_text(encoding="utf-8").split()) if MEANING_WORDS.exists() else frozenset()

    @classmethod
    def __spell(cls, word):
        letters, after_consonant, at = "", False, 0
        while at < len(word):
            consonant = next((pair for pair in cls.CONSONANTS if word.startswith(pair[0], at)), None)
            if consonant:
                letters += ("्" if after_consonant else "") + consonant[1]
                at += len(consonant[0])
            else:
                sound, alone, joined = next(vowel for vowel in cls.VOWELS if word.startswith(vowel[0], at))
                at += len(sound)
                letters += alone if not after_consonant else "ा" if sound == "a" and at == len(word) else joined
            after_consonant = bool(consonant)
        return letters


class OneWay:
    """IndicTrans2 in one direction."""

    def __init__(self, folder, source, target):
        self.__model = ctranslate2.Translator(str(folder), device="cpu", compute_type="int8", intra_threads=4)
        self.__pieces = sentencepiece.SentencePieceProcessor(model_file=str(folder / "model.SRC"))
        self.__languages = [source, target]

    def translate(self, sentences):
        found = self.__model.translate_batch([self.__languages + self.__pieces.encode(s, out_type=str) for s in sentences],
                                             beam_size=4, max_decoding_length=256, no_repeat_ngram_size=5)
        return ["".join(result.hypotheses[0]).replace("\u2581", " ").strip() for result in found]


class Translator:
    DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
    QUOTES = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})
    FRIENDLY_NA = re.compile(r"\s+न(?=\s*(?:यार|[.,!?।]|$))")  # "सुनाऊ न" is a friendly please, but was read as "don't"
    SHORT_FORMS = ((r"\b([Cc])an't\b", r"\1annot"), (r"\b([Ww])on't\b", r"\1ill not"), (r"n't\b", " not"))
    NAMES = {"बिज्नलेटिक्स": "Bizznalatics", "बिज्नालेटिक्स": "Bizznalatics", "डसेन": "दशैं", "डशेन": "दशैं", "दशैन": "दशैं", "दशें": "दशैं", "खाल्टी": "खल्ती", "ईसेवा": "इसेवा"}
    FESTIVALS = ((re.compile(r"द[शस]ै[ंँ]"), "Dashain "), (re.compile(r"तिहार"), "Tihar "))  # it read Dashain as "decade"
    REMEMBERED = 200  # messages whose English is kept, so the chat can look back without translating them again

    def __init__(self):
        self.__nepali = OneWay(TO_NEPALI, "eng_Latn", "npi_Deva")
        self.__english = OneWay(TO_ENGLISH, "npi_Deva", "eng_Latn")
        self.__originals = OrderedDict()
        self.__lock = Lock()

    @staticmethod
    def is_ready():
        return ctranslate2 is not None and all((folder / "model.bin").exists() for folder in (TO_NEPALI, TO_ENGLISH))

    @staticmethod
    def sentences(text):
        """One sentence at a time, which is how the model learned. The full stop of 2.5 or 1. does not end one."""
        return [part.strip() for part in re.split(r"(?<=[!?।])[\"')]*\s+|(?<=[^\d\s]\.)[\"')]*\s+|\n+", text) if re.search(r"\w", part)]

    @classmethod
    def __spaced(cls, sentence):
        """Punctuation apart from the words, also how it learned: don't becomes don 't."""
        sentence = re.sub(r"(?<=\w)'(?=\w)", " '", sentence.translate(cls.QUOTES).replace('"', ""))
        return " ".join(re.sub(r"([!?।;()]|[.,:](?!\d))", r" \1 ", sentence).split())

    @staticmethod
    def __joined(text):
        return re.sub(r"\s+([.,!?।;:)%])", r"\1", re.sub(r"\s+'\s?(?=\w)", "'", text)).replace("( ", "(")

    def to_nepali(self, text):
        text = text.translate(self.QUOTES)
        original = text
        for short, full in self.SHORT_FORMS:
            text = re.sub(short, full, text)
        found = self.__nepali.translate([self.__spaced(s) for s in self.sentences(text)])
        nepali = self.__joined(" ".join(found)).replace('"', "").replace("दुः ख", "दुःख")
        if ":" in text:  # it writes a colon as the Nepali letter that looks like one
            nepali = re.sub(r"(?<!दु)ः(?=\s|\d|$)", ":", nepali)
        for wrong, right in self.NAMES.items():
            nepali = nepali.replace(wrong, right)
        self.__remember(nepali, original)
        return nepali

    def __remember(self, nepali, english):
        with self.__lock:
            self.__originals[nepali] = english
            while len(self.__originals) > self.REMEMBERED:
                self.__originals.popitem(last=False)

    def to_english(self, text):
        """Of Nepali in either kind of letters. English is given back as it is."""
        with self.__lock:
            known = self.__originals.get(text)
        if known:
            return known
        typed = text
        if not NEPALI_LETTERS.search(text):
            if not RomanNepali.is_it(text):
                return text
            text = RomanNepali.to_letters(text)
        text = self.FRIENDLY_NA.sub("", text.translate(self.DIGITS))
        for name, english in self.FESTIVALS:
            text = name.sub(english, text)
        english = self.__joined(" ".join(self.__english.translate([self.__spaced(s) for s in self.sentences(text)])))
        self.__remember(typed, english)
        return english


@lru_cache(maxsize=1)
def _load():
    try:
        return Translator() if Translator.is_ready() else None
    except (ValueError, OSError, RuntimeError):  # for example too little free memory
        return None


_loading = Lock()


def translator():
    """The one translator of the app, loaded when it is first needed. None if it cannot run here."""
    with _loading:
        return _load()
