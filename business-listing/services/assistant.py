"""Answers questions about the business, such as "what are my profits?".

1. Question reads the words: which topic, which days, and which product, channel or payment method.
2. Each Topic knows one kind of answer. The topic whose words fit best replies.

Every figure comes from SalesReport, so an answer always matches the dashboard and is never made up.
The assistant runs on this computer and sends nothing to other companies.
"""
import re
from abc import ABC, abstractmethod
from difflib import get_close_matches

from models import Sale
from services.stock_advisor import StockAdvisor
from utils.formatting import Money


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
    PERIODS = {"day": 1, "week": 7, "month": 30, "quarter": 90, "year": 365}
    MAX_DAYS = 365

    def __init__(self, text, known_words, products=()):
        words = re.findall(r"[a-z0-9]+", text.lower().replace("e-sewa", "esewa").replace("wi-fi", "wifi"))
        self.__products = self.__find_products(words, products)
        self.__words = [self.__correct(word, known_words) for word in words]
        self.__days = self.__find_days(self.__words)

    words = property(lambda self: set(self.__words))
    text = property(lambda self: f" {' '.join(self.__words)} ")
    products = property(lambda self: self.__products)
    days = property(lambda self: self.__days)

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
        best, best_score = [], 0.5
        for product in products:
            name = [simple(w) for w in re.findall(r"[a-z0-9]+", product.name.lower().replace("wi-fi", "wifi"))]
            # The last word says what the thing is, so "printer" counts but "business" alone does not.
            score = sum(w in asked for w in name) / len(name) + (0.5 if name and name[-1] in asked else 0)
            if score > best_score:
                best, best_score = [product], score
            elif score == best_score and best:
                best.append(product)
        return best

    @classmethod
    def __find_days(cls, words):
        for i, word in enumerate(words):
            unit = cls.PERIODS.get(word.removesuffix("s"))
            if unit:
                count = int(words[i - 1]) if i and words[i - 1].isdigit() and len(words[i - 1]) < 4 else 1
                return min(max(count * unit, 1), cls.MAX_DAYS)
        if "today" in words:
            return 1
        return 365 if {"annual", "annually", "yearly"} & set(words) else 30

    @property
    def filters(self):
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


class Topic(ABC):
    """One kind of question. `words` says how strongly each word or phrase points to this topic."""

    words = {}
    next_questions = ()

    def score(self, question):
        return sum(weight for phrase, weight in self.words.items() if f" {phrase} " in question.text)

    @abstractmethod
    def answer(self, question, report):
        """Returns (sentence, [(label, value), ...])."""

    @staticmethod
    def _change(value):
        if value is None:
            return ""
        if abs(value) < 0.5:
            return " That is about the same as the period before."
        return f" That is {'up' if value > 0 else 'down'} {abs(value):g}% on the period before."


class ProfitTopic(Topic):
    words = {"profit": 5, "profits": 5, "profitable": 5, "earn": 4, "earned": 4, "earning": 4, "earnings": 4,
             "margin": 5, "margins": 5, "net": 2, "make": 1, "made": 1, "making": 1, "money": 1, "loss": 4,
             "did i make": 2, "nafa": 5, "naafa": 5, "munafa": 5}
    next_questions = ("What did I spend?", "Which payment method earns the most?", "What are my profits this year?")

    def answer(self, question, report):
        only = question.filters
        total = report.total(**only)
        if only:
            text = (f"{report.period_name} you made {Money.short(total['profit'])} profit on sales{question.about}. "
                    f"The sales came to {Money.short(total['revenue'])}, and the cost of the goods is already taken off.")
            if set(only.get("channels", ())) & set(Sale.AD_CHANNELS) and len(only) == 1:
                spend = sum(p["spend"] for p in report.ad_platforms if p["key"] in only["channels"])
                text += f" You spent {Money.short(spend)} on those adverts, so {Money.short(total['profit'] - spend)} is left."
            return text + self._change(report.change("profit", **only)), [
                ("Profit before adverts" if "channels" in only else "Profit", Money.short(total["profit"])),
                ("Sales", Money.short(total["revenue"])), ("Units sold", f"{total['units']:,}")]
        profit = report.profit
        word = "profit" if profit >= 0 else "loss"
        margin = profit / total["revenue"] * 100 if total["revenue"] else 0
        return (f"{report.period_name} you made a {word} of {Money.short(abs(profit))}.{self._change(report.profit_change)} "
                "Rent, wages and other running costs are not taken off, because they are not recorded here."), [
            ("Sales", Money.short(total["revenue"])), ("Cost of goods", Money.short(report.cost_of_goods)),
            ("Adverts", Money.short(report.ads["spend"])), ("Profit", Money.short(profit)),
            ("Profit margin", f"{margin:.1f}%")]


class RevenueTopic(Topic):
    words = {"revenue": 5, "revenues": 5, "sales": 3, "sale": 3, "turnover": 5, "income": 4, "received": 3,
             "receive": 3, "collected": 3, "money": 2, "made": 1, "make": 1, "come": 1, "came": 1, "bikri": 5, "how much from": 5, "much came from": 5}
    next_questions = ("What are my profits?", "Where do my sales come from?", "How did customers pay?")

    def answer(self, question, report):
        only = question.filters
        total, whole = report.total(**only), report.total()["revenue"]
        text = (f"{report.period_name} you took {Money.short(total['revenue'])} in sales{question.about}."
                + self._change(report.change("revenue", **only)))
        facts = [("Revenue", Money.short(total["revenue"])), ("Units sold", f"{total['units']:,}"),
                 ("Profit on these goods", Money.short(total["profit"]))]
        if only and whole:
            facts.append(("Share of all sales", f"{total['revenue'] / whole * 100:.0f}%"))
        return text, facts


class UnitsTopic(Topic):
    words = {"how many": 2, "units": 4, "sold": 4, "quantity": 3, "sell": 2}
    next_questions = ("Which products sell the most?", "How much stock is left?")

    def answer(self, question, report):
        only = question.filters
        total = report.total(**only)
        text = f"{report.period_name} you sold {total['units']:,} units{question.about}." + self._change(
            report.change("units", **only))
        facts = [("Units sold", f"{total['units']:,}"), ("Revenue", Money.short(total["revenue"]))]
        facts += [("Left in stock" if len(question.products) == 1 else f"{p.name} left", f"{p.stock:,}")
                  for p in question.products]
        return text, facts


class CostTopic(Topic):
    words = {"spend": 4, "spent": 4, "cost": 4, "costs": 4, "expense": 5, "expenses": 5, "kharcha": 5}
    next_questions = ("Are my ads working?", "What are my profits?")

    def answer(self, question, report):
        goods, ads = report.cost_of_goods, report.ads["spend"]
        if question.filters.get("channels") and set(question.filters["channels"]) & set(Sale.AD_CHANNELS):
            return (f"{report.period_name} you spent {Money.short(ads)} on adverts.",
                    [(p["name"], Money.short(p["spend"])) for p in report.ad_platforms])
        return (f"{report.period_name} you spent {Money.short(goods + ads)}: {Money.short(goods)} on the goods you "
                f"sold and {Money.short(ads)} on adverts. Rent and wages are not recorded here."), [
            ("Cost of goods", Money.short(goods)), ("Adverts", Money.short(ads))]


class PaymentsTopic(Topic):
    words = {"payment": 4, "payments": 4, "pay": 4, "paid": 3, "wallet": 4, "wallets": 4, "method": 2, "methods": 2}
    next_questions = ("How much came from eSewa?", "How much cash did I receive?")

    def answer(self, question, report):
        if question.filters.get("payment"):
            return RevenueTopic().answer(question, report)
        rows = report.payments
        if not rows:
            return "There are no payments in this period.", []
        return (f"{report.period_name} most of your money came by {rows[0]['name']}: {Money.short(rows[0]['revenue'])}, "
                f"which is {rows[0]['share']:.0f}% of sales. It also earned the most profit there, "
                f"{Money.short(rows[0]['profit'])}." if rows[0]["profit"] == max(r["profit"] for r in rows) else
                f"{report.period_name} most of your money came by {rows[0]['name']}: "
                f"{Money.short(rows[0]['revenue'])}, which is {rows[0]['share']:.0f}% of sales."), [
            (r["name"], f"{Money.short(r['revenue'])}, profit {Money.short(r['profit'])}") for r in rows]


class ChannelsTopic(Topic):
    words = {"channel": 5, "channels": 5, "source": 4, "sources": 4, "where": 4, "come from": 3, "coming from": 3}
    next_questions = ("How much came from emails?", "Are my ads working?")

    def answer(self, question, report):
        rows = report.channels
        if not rows:
            return "There are no sales in this period.", []
        return (f"{report.period_name} your biggest source of sales was {rows[0]['name']}, "
                f"with {Money.short(rows[0]['revenue'])} or {rows[0]['share']:.0f}% of the total."), [
            (r["name"], f"{Money.short(r['revenue'])} ({r['share']:.0f}%)") for r in rows]


class AdsTopic(Topic):
    words = {"roas": 8, "ad": 3, "ads": 3, "advert": 3, "adverts": 3, "advertising": 3, "advertisement": 3,
             "marketing": 3, "facebook": 2, "google": 2, "tiktok": 2, "platform": 5, "platforms": 5, "campaign": 2, "campaigns": 2, "working": 2,
             "success": 2, "successful": 2, "return": 2}
    next_questions = ("What did I spend on ads?", "How much came from Facebook?", "What is my email delivery rate?")

    def answer(self, question, report):
        ads, rows = report.ads, report.ad_platforms
        if not rows:
            return "No advert spending is recorded for this period.", []
        text = (f"{report.period_name} every rupee you put into adverts brought back Rs {ads['roas']:g} in sales. "
                f"After paying for the goods, {ads['weeks_won']} of {ads['weeks']} ad weeks made money.")
        if len(rows) > 1:
            text += f" {rows[0]['name']} did best and {rows[-1]['name']} did worst."
        return text, [("Spent", Money.short(ads["spend"])), ("Sales from adverts", Money.short(ads["revenue"])),
                      ("Left after goods and adverts", Money.short(ads["profit"]))] + [
            (p["name"], f"{p['roas']:g}x, {Money.short(p['profit'])} left") for p in rows]


class EmailTopic(Topic):
    words = {"email": 3, "emails": 3, "newsletter": 4, "deliverability": 7, "delivery": 3, "delivered": 4, "open": 2,
             "opened": 3, "open rate": 5, "bounce": 5, "bounced": 5, "spam": 4, "inbox": 4}
    next_questions = ("How much revenue came from emails?", "Are my ads working?")

    def answer(self, question, report):
        emails = report.emails
        if not emails["sent"]:
            return "No emails are recorded for this period.", []
        rate = emails["delivery_rate"]
        view = "That is healthy." if rate >= 95 else "Aim for 95% or more. Remove addresses that keep failing."
        return (f"{report.period_name} {rate:g}% of your emails arrived. {view} "
                f"{emails['open_rate']:g}% of those were opened."), [
            ("Sent", f"{emails['sent']:,}"), ("Arrived", f"{emails['delivered']:,}"),
            ("Opened", f"{emails['opened']:,}"), ("Clicked", f"{emails['clicked']:,}"),
            ("Sales from emails", Money.short(report.total(channels=("email",))["revenue"]))]


class ReviewsTopic(Topic):
    words = {"review": 6, "reviews": 6, "rating": 6, "ratings": 6, "stars": 5, "feedback": 5, "customers say": 5,
             "customers think": 5, "complaints": 5}
    next_questions = ("What are my profits?", "How much did the store sell?")

    def answer(self, question, report):
        reviews = report.reviews
        if not reviews["count"]:
            return "There are no store reviews in this period.", []
        latest = reviews["latest"][0]
        text = f"{report.period_name} customers gave your store {reviews['average']:g} out of 5, from {reviews['count']} reviews."
        if latest.comment:
            text += f" The newest one says: “{latest.comment}”"
        return text, [(f"{stars} star{'s' if stars > 1 else ''}", str(count)) for stars, count in reviews["stars"]]


class StockTopic(Topic):
    words = {"stock": 4, "inventory": 5, "left": 4, "remaining": 4, "remain": 3, "available": 3, "have": 1}
    next_questions = ("What should I restock?", "Which stock should I reduce?")

    def answer(self, question, report):
        if len(question.products) == 1:
            product = question.products[0]
            item = next(a for a in StockAdvisor([product], report.weekly_units()).advice())
            lasts = (f"At the current pace that lasts about {item['lasts_days']} days." if item["lasts_days"] is not None
                     else "It has not been selling lately.")
            return (f"You have {product.stock:,} units of {product.name} left. {lasts}"), [
                ("Left", f"{product.stock:,}"), ("Selling per day", f"{item['per_day']:.1f}"),
                ("Supplier takes", f"{product.lead_days} days")]
        rows = sorted(question.products or report.products, key=lambda p: p.stock)
        return (f"You have {sum(p.stock for p in rows):,} units left across {len(rows)} products. "
                f"They cost you {Money.short(sum(p.stock_value for p in rows))} to buy."), [(p.name, f"{p.stock:,} left") for p in rows]


class BestSellersTopic(Topic):
    words = {"best": 4, "top": 5, "most": 3, "popular": 5, "best selling": 5, "selling more": 5, "bestseller": 7,
             "bestsellers": 7, "which product": 4, "which products": 4, "most profit": 5, "product": 1, "products": 1, "sell": 1, "selling": 1, "highest": 3}
    next_questions = ("Which products sell the least?", "What should I restock?")

    def answer(self, question, report):
        rows = report.product_sales[:5]
        if not rows:
            return "Add your products first, then I can rank them.", []
        earner = max(report.product_sales, key=lambda r: r["profit"])
        return (f"{report.period_name} {rows[0]['product'].name} sold the most, {rows[0]['units']:,} units. "
                f"{earner['product'].name} earned the most profit, {Money.short(earner['profit'])}."), [
            (r["product"].name, f"{r['units']:,} sold, {Money.short(r['revenue'])}") for r in rows]


class SlowSellersTopic(Topic):
    words = {"worst": 5, "slow": 5, "slowest": 6, "least": 5, "selling less": 6, "less": 3, "lowest": 4, "poor": 3,
             "not selling": 6, "which product": 4, "which products": 4, "product": 1, "products": 1, "sell": 1, "selling": 1}
    next_questions = ("Which stock should I reduce?", "Which products sell the most?")

    def answer(self, question, report):
        rows = report.product_sales[::-1][:5]
        if not rows:
            return "Add your products first, then I can rank them.", []
        return (f"{report.period_name} {rows[0]['product'].name} sold the least, {rows[0]['units']:,} units, "
                f"and you still have {rows[0]['product'].stock:,} of them."), [
            (r["product"].name, f"{r['units']:,} sold, {r['product'].stock:,} left") for r in rows]


class RestockTopic(Topic):
    words = {"restock": 8, "reorder": 8, "refill": 7, "order": 4, "buy": 4, "increase": 5, "more stock": 5,
             "run out": 7, "running out": 7, "running low": 7, "low": 2, "stock up": 6, "stock more": 6, "buy more": 4, "should": 1, "stock": 1}
    next_questions = ("Which stock should I reduce?", "Which products sell the most?")

    def answer(self, question, report):
        products = question.products or report.products
        rows = StockAdvisor(products, report.weekly_units()).only("increase")
        if not rows:
            return f"You do not need to order {question.product_names or 'anything'} right now. There is enough until a new delivery could arrive.", []
        first = rows[0]
        return (f"Order {first['quantity']:,} of {first['product'].name} first. You have {first['product'].stock:,} left, "
                f"which lasts about {first['lasts_days']} days, and the supplier takes {first['product'].lead_days}. "
                f"Waiting could cost about {Money.short(first['amount'])} of profit in the next month."), [
            (a["product"].name, f"order {a['quantity']:,} ({Money.short(a['order_cost'])})") for a in rows]


class ReduceTopic(Topic):
    words = {"reduce": 8, "decrease": 7, "cut": 4, "overstock": 8, "overstocked": 8, "too much": 6, "too many": 6,
             "less stock": 7, "excess": 6, "clear": 3, "stop ordering": 7, "should": 1, "stock": 1}
    next_questions = ("What should I restock?", "Which products sell the least?")

    def answer(self, question, report):
        products = question.products or report.products
        rows = StockAdvisor(products, report.weekly_units()).only("reduce")
        if not rows:
            return "None of that stock is too high for how fast it sells.", []
        first = rows[0]
        lasts = f"enough for about {first['lasts_days']} days" if first["lasts_days"] is not None else "and none are selling"
        return (f"Stop ordering {first['product'].name} for now. You have {first['product'].stock:,}, {lasts}. "
                f"Selling the spare {first['quantity']:,} would free {Money.short(first['amount'])}."), [
            (a["product"].name, f"{a['quantity']:,} too many ({Money.short(a['amount'])})") for a in rows]


class GrowthTopic(Topic):
    words = {"growth": 6, "growing": 6, "grow": 4, "compare": 5, "compared": 5, "trend": 5, "doing": 3, "how is": 1,
             "summary": 6, "overview": 6, "performance": 5, "performing": 4, "business": 1}
    next_questions = ("What are my profits?", "What should I restock?", "Are my ads working?")

    def answer(self, question, report):
        change = report.change("revenue")
        total = report.total()
        return (f"{report.period_name} you sold {Money.short(total['revenue'])} and kept {Money.short(report.profit)} "
                f"after goods and adverts." + self._change(change).replace("That is", "Sales are")), [
            ("Revenue", Money.short(total["revenue"])), ("Profit", Money.short(report.profit)),
            ("Units sold", f"{total['units']:,}"), ("Return on adverts", f"{report.ads['roas']:g}x"),
            ("Emails that arrived", f"{report.emails['delivery_rate']:g}%"),
            ("Store rating", f"{report.reviews['average']:g} out of 5")]


class Assistant:
    """Picks the topic that fits a question best and lets it answer (polymorphism)."""

    TOPICS = (ProfitTopic(), RevenueTopic(), UnitsTopic(), CostTopic(), PaymentsTopic(), ChannelsTopic(), AdsTopic(),
              EmailTopic(), ReviewsTopic(), StockTopic(), BestSellersTopic(), SlowSellersTopic(), RestockTopic(),
              ReduceTopic(), GrowthTopic())
    STARTERS = ("What are my profits?", "What should I restock?", "How much came from eSewa?", "Are my ads working?")
    GREETINGS = {"hi", "hello", "hey", "namaste"}
    LEAST_SCORE = 3
    MAX_LENGTH = 300

    KNOWN_WORDS = {word for topic in TOPICS for phrase in topic.words for word in phrase.split()}.union(
        *Question.CHANNELS.values(), *Question.PAYMENTS.values(), Question.PERIODS)

    def __init__(self, report):
        self.__report = report

    def best_topic(self, question):
        topic = max(self.TOPICS, key=lambda t: t.score(question))
        if topic.score(question) >= self.LEAST_SCORE:
            return topic
        if question.products:  # "what about laptops?"
            return next(t for t in self.TOPICS if isinstance(t, UnitsTopic))
        if question.filters:  # "and cash?"
            return next(t for t in self.TOPICS if isinstance(t, RevenueTopic))
        return None

    def ask(self, text):
        if not self.__report.has_data:
            return self.__reply("I cannot see any sales yet. Add your products and sales on the Sales & Stock page, "
                                "then ask me again.")
        question = Question(text, self.KNOWN_WORDS, self.__report.products)
        topic = self.best_topic(question)
        if topic is None:
            if question.words & self.GREETINGS:
                return self.__reply("Hello! Ask me anything about your business.", follow_ups=self.STARTERS)
            return self.__reply("I can only answer questions about your business: profit, sales, payments, adverts, "
                                "emails, store reviews, products and stock. Try one of these.", follow_ups=self.STARTERS)
        report = self.__report.for_days(question.days)
        sentence, facts = topic.answer(question, report)
        return self.__reply(sentence, facts, topic.next_questions, report.dates)

    @staticmethod
    def __reply(sentence, facts=(), follow_ups=(), dates=""):
        return {"text": sentence, "facts": [{"label": label, "value": value} for label, value in facts],
                "follow_ups": list(follow_ups), "dates": dates}
