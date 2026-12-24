import re
from difflib import get_close_matches

from app.models import Sale


class Question:
    """What the owner typed, split into the parts the topics need."""

    CHANNELS = {
        ("store",): {"store", "shop", "physical", "counter"}, ("website",): {"website", "site", "online", "web"},
        ("email",): {"email", "emails", "newsletter"}, ("facebook",): {"facebook", "fb", "instagram", "meta"},
        ("google",): {"google"}, ("tiktok",): {"tiktok"},
        Sale.AD_CHANNELS: {"ad", "ads", "advert", "adverts", "advertising", "advertisement", "marketing"},
    }
    CHANNEL_TEXT = {"store": "the physical store", "website": "the website", "email": "emails",
                    "facebook": "Facebook ads", "google": "Google ads", "tiktok": "TikTok ads"}
    PAYMENTS = {"cash": {"cash", "cod"}, "esewa": {"esewa"}, "khalti": {"khalti"}, "fonepay": {"fonepay", "qr"},
                "card": {"card", "cards", "visa"}, "bank": {"bank", "transfer"}}
    # What a question can be about at once, and which figure it wants
    COMPARING = {"compare", "compared", "comparison", "vs", "versus", "or", "better", "between", "difference", "and"}
    METRICS = {"profit": {"profit", "profits", "earn", "earned", "margin", "nafa", "munafa"},
               "units": {"units", "many", "quantity", "sold"}}
    MONTHS = {name: i // 2 + 1 for i, name in enumerate((
        "january", "jan", "february", "feb", "march", "mar", "april", "apr", "may", "may", "june", "jun", "july", "jul",
        "august", "aug", "september", "sep", "october", "oct", "november", "nov", "december", "dec"))}
    NUMBERS = {"two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
               "nine": "9", "ten": "10", "twelve": "12"}
    PERIODS = {"day": 1, "week": 7, "month": 30, "quarter": 90, "year": 365}
    MAX_DAYS = 365

    def __init__(self, text, known_words, products=()):
        words = re.findall(r"[a-z0-9]+", text.lower().replace("e-sewa", "esewa").replace("wi-fi", "wifi"))
        self.__products = self.__find_products(words, products)
        self.__words = [self.__correct(self.NUMBERS.get(word, word), known_words) for word in words]
        self.__days = self.__find_days(self.__words)
        self.__month = self.__find_month(self.__words)
        self.__filters = self.__find_filters()

    words = property(lambda self: set(self.__words))
    filters = property(lambda self: self.__filters)
    month = property(lambda self: self.__month)
    has_period = property(lambda self: self.__days is not None or self.__month is not None)
    text = property(lambda self: f" {' '.join(self.__words)} ")
    products = property(lambda self: self.__products)
    days = property(lambda self: self.__days or 30)

    def follow(self, earlier):
        """Fills what "and khalti?" leaves out with the period and filters of the question before it."""
        if self.__days is None and self.__month is None:
            self.__days, self.__month = earlier.__days, earlier.__month
        kept = {k: v for k, v in earlier.__filters.items() if k not in self.__filters}
        self.__filters = {**kept, **self.__filters}
        if "product_ids" in kept:
            self.__products = earlier.__products

    @property
    def weeks_ahead(self):
        """How many weeks a forecast should cover, from 1 to 12."""
        return min(max(round(self.days / 7), 1), 12)

    @property
    def metric(self):
        return next((metric for metric, words in self.METRICS.items() if words & self.words), "revenue")

    @staticmethod
    def __correct(word, known_words):
        """Fixes small typing mistakes: 'proffit' becomes 'profit'."""
        if len(word) < 5 or word in known_words:
            return word
        close = get_close_matches(word, known_words, n=1, cutoff=0.82)
        return close[0] if close else word

    @staticmethod
    def __find_products(words, products):
        """The products whose names share most words with the question. 'printers' finds every printer."""
        def simple(word):
            return word[:-1] if len(word) > 3 and word.endswith("s") else word
        asked = {simple(w) for w in words}
        best, best_score, named = [], 0.5, []
        for product in products:
            name = [simple(w) for w in re.findall(r"[a-z0-9]+", product.name.lower().replace("wi-fi", "wifi"))]
            if name and all(w in asked for w in name):
                named.append(product)  # every full name counts, so two products can be compared
            # The last word says what the thing is, so "printer" counts but "business" alone does not.
            score = sum(w in asked for w in name) / len(name) + (0.5 if name and name[-1] in asked else 0)
            if score > best_score:
                best, best_score = [product], score
            elif score == best_score and best:
                best.append(product)
        return best if len(best) > len(named) else named

    @classmethod
    def __find_days(cls, words):
        for i, word in enumerate(words):
            unit = cls.PERIODS.get(word.removesuffix("s"))
            if unit:
                count = int(words[i - 1]) if i and words[i - 1].isdigit() and len(words[i - 1]) < 4 else 1
                return min(max(count * unit, 1), cls.MAX_DAYS)
        if "today" in words:
            return 1
        return 365 if {"annual", "annually", "yearly"} & set(words) else None

    @classmethod
    def __find_month(cls, words):
        """(month, year or None) for 'in November' or 'november 2026'."""
        for i, word in enumerate(words):
            if word in cls.MONTHS and (word not in ("may", "march", "mar") or i and words[i - 1] in ("in", "for", "of", "last", "during")):
                after = words[i + 1] if i + 1 < len(words) else ""
                return cls.MONTHS[word], int(after) if re.fullmatch(r"20\d\d", after) else None
        return None

    @property
    def sides(self):
        """The things to put side by side, as (name, filter) pairs, or nothing when it is not a comparison."""
        if not self.COMPARING & self.words:
            return []
        payments = [(Sale.PAYMENTS[key], {"payment": key}) for key, names in self.PAYMENTS.items() if names & self.words]
        channels = [("Adverts" if len(keys) > 1 else Sale.CHANNELS[keys[0]], {"channels": keys})
                    for keys, names in self.CHANNELS.items() if names & self.words]
        products = [(p.name, {"product_ids": {p.id}}) for p in self.__products]
        if len(channels) > 2 or any(name in ("Facebook ads", "Google ads", "TikTok ads") for name, _ in channels):
            channels = [side for side in channels if side[0] != "Adverts"]  # "facebook ads" is not "adverts" as well
        return max((payments, channels, products), key=len) if max(map(len, (payments, channels, products))) > 1 else []

    def __find_filters(self):
        """The part of the business the question is about, ready for SalesReport.total()."""
        found = {}
        for channels, names in self.CHANNELS.items():
            if names & self.words:
                found["channels"] = channels
                break
        for payment, names in self.PAYMENTS.items():
            if names & self.words:
                found["payment"] = payment
                break
        if self.__products:
            found["product_ids"] = {p.id for p in self.__products}
        return found

    @property
    def about(self):
        """' of Business Laptop', ' from the website', ' paid by Khalti' or nothing."""
        found, text = self.filters, ""
        if self.__products:
            text += f" of {self.product_names}"
        if "channels" in found:
            channels = found["channels"]
            text += " from adverts" if len(channels) > 1 else f" from {self.CHANNEL_TEXT[channels[0]]}"
        if "payment" in found:
            text += f" paid by {Sale.PAYMENTS[found['payment']]}"
        return text

    @property
    def product_names(self):
        return " and ".join(p.name for p in self.__products)
