"""Answers questions about the business, such as "what are my profits?".

1. Question reads the words: which days, and which product, channel or payment method. Nepali words are
   turned into the English ones first (NepaliReader).
2. TopicClassifier, which we trained, says which topic the question is about. Strong words count as well.
3. The Topic works out the answer and the chart from SalesReport, and NepaliAnswers puts it in Nepali.
The AI only helps to understand the question. It never writes a figure, so nothing can be made up, and nothing
leaves this computer.
"""
import re

from services.nepali import NepaliAnswers, NepaliReader, NepaliWriter
from services.question import Question
from services.topic_classifier import topic_classifier
from services.topics import (AdsTopic, AdviceTopic, BestSellersTopic, ChannelsTopic, CompareTopic, CostTopic, EmailTopic,
                             ForecastTopic, GrowthTopic, PaymentsTopic, ProfitTopic, ReduceTopic, RestockTopic,
                             RevenueTopic, ReviewsTopic, SlowSellersTopic, StockTopic, TrendTopic, UnitsTopic, WhyTopic)
from utils.formatting import Money


class Assistant:
    """Picks the topic that fits a question best and lets it answer (polymorphism)."""

    TOPICS = (ProfitTopic(), RevenueTopic(), UnitsTopic(), CostTopic(), PaymentsTopic(), ChannelsTopic(), AdsTopic(),
              EmailTopic(), ReviewsTopic(), StockTopic(), BestSellersTopic(), SlowSellersTopic(), RestockTopic(),
              ReduceTopic(), GrowthTopic(), TrendTopic(), CompareTopic(), ForecastTopic(), WhyTopic(), AdviceTopic())
    STARTERS = ("What are my profits?", "What should I restock?", "Compare eSewa and Khalti", "What will I sell next month?")
    GREETINGS = {"hi", "hello", "hey", "namaste", "नमस्ते", "नमस्कार"}
    THANKS = {"thanks", "thank", "dhanyabad", "धन्यवाद"}
    FOLLOWING = ("and ", "what about", "how about", "also ", "same for", "but ", "ani ", "अनि ", "र ")
    STRONG_WORDS = 3        # points from words that are enough on their own
    LIKELY = 0.25           # below this chance the classifier is only guessing
    CLASSIFIER_POINTS = 12  # for a chance of 100%, next to 3 to 8 for a strong word
    MAX_LENGTH = 300
    MEMORY = 4              # earlier questions it takes into account

    KNOWN_WORDS = {word for topic in TOPICS for phrase in topic.words for word in phrase.split()}.union(
        *Question.CHANNELS.values(), *Question.PAYMENTS.values(), Question.PERIODS, Question.MONTHS, Question.METRICS["units"])

    def __init__(self, report, classifier=topic_classifier):
        self.__report = report
        self.__classifier = classifier()

    @staticmethod
    def warm_up():
        """Loads the models in advance, so the first question is not slow."""
        topic_classifier().likely("hello", "en")

    # ---------- understanding ----------
    def __best_topic(self, text, question, language):
        """The topic of this question on its own, or None."""
        chance = self.__classifier.likely(text, language)
        # A Nepali question has only been translated in part, so its words say little. Comparisons are the exception.
        words = {t: t.score(question) if language == "en" or isinstance(t, CompareTopic) else 0 for t in self.TOPICS}
        if language == "en" and question.filters and max(words.values()) < self.STRONG_WORDS and text.lower().startswith(self.FOLLOWING):
            return None  # "what about printers?" names a part, not a topic
        topic = max(self.TOPICS, key=lambda t: words[t] + self.CLASSIFIER_POINTS * chance.get(t.name(), 0))
        if words[topic] >= self.STRONG_WORDS:
            return topic
        sure = chance.get(topic.name(), 0)
        return topic if sure >= self.LIKELY and sure > chance.get("Other", 0) else None

    def __read(self, text, earlier):
        """(question, topic, language). `earlier` is what was asked before, so "and khalti?" makes sense."""
        language = "ne" if NepaliReader.is_nepali(text) else "en"
        question = Question(NepaliReader.to_english(text) if language == "ne" else text, self.KNOWN_WORDS, self.__report.products)
        topic = self.__best_topic(text, question, language)
        if earlier and earlier[1]:
            leads_on = text.lower().lstrip().startswith(self.FOLLOWING) or len(text.split()) <= 2
            has_part = question.filters or question.has_period
            if has_part and (topic is None or leads_on and earlier[1].any_part and not question.sides):
                question.follow(earlier[0])
                return question, earlier[1], language
        if topic is None and question.filters:  # "what about laptops?" with nothing asked before
            kind = UnitsTopic if question.products else RevenueTopic
            topic = next(t for t in self.TOPICS if isinstance(t, kind))
        return question, topic, language

    def topic_of(self, text):
        """The name of the topic a question is about, or None. For the tests."""
        topic = self.__read(text, None)[1]
        return topic.name() if topic else None

    # ---------- answering ----------
    def ask(self, text, history=()):
        """history: the questions asked just before this one, oldest first."""
        nepali = NepaliReader.is_nepali(text)
        language = "ne" if nepali else "en"
        if not self.__report.has_data:
            return self.__reply(language, NepaliAnswers.NO_SALES if nepali else
                                "I cannot see any sales yet. Add your products and sales on the Sales & Stock page, then ask me again.")
        understood = None
        for asked in (*history[-self.MEMORY:], text):
            understood = self.__read(asked, understood)
        question, topic, _ = understood
        words = set(re.findall(r"[^\s?.,!।]+", text.lower()))
        if topic is None or len(words) <= 2 and words & (self.GREETINGS | self.THANKS):
            if words & self.GREETINGS:
                sentence = NepaliAnswers.HELLO if nepali else "Hello! Ask me anything about your business."
            elif words & self.THANKS:
                sentence = NepaliAnswers.WELCOME if nepali else "You are welcome. Anything else you want to know?"
            else:
                sentence = NepaliAnswers.ONLY_BUSINESS if nepali else (
                    "I can only answer questions about your business: profit, sales, payments, adverts, emails, "
                    "store reviews, products and stock. Try one of these.")
            return self.__reply(language, sentence, follow_ups=self.STARTERS)
        report = self.__report
        if topic.right_now:
            pass  # stock, forecasts and advice always start from the latest figures
        elif question.month:
            report = report.for_month(*question.month)
        else:
            report = report.for_days(question.days)
        sentence, facts = topic.answer(question, report)
        chart = topic.chart(question, report)
        if nepali:
            sentence = NepaliAnswers(question, report, (sentence, facts)).write(topic.name())
        return self.__reply(language, sentence, chart.without_repeats(facts) if chart else facts, topic.next_questions,
                            NepaliWriter.dates(report) if nepali else report.dates, chart)

    def __reply(self, language, sentence, facts=(), follow_ups=(), dates="", chart=None):
        nepali = language == "ne"

        def show(text):
            return NepaliWriter.label(text, self.__report.products) if nepali else text
        return {"language": language, "text": sentence,
                "speech": NepaliWriter.spoken(sentence) if nepali else Money.spoken(sentence),
                "facts": [{"label": show(label), "value": show(value)} for label, value in facts],
                "follow_ups": [NepaliWriter.FOLLOW_UPS.get(q, q) if nepali else q for q in follow_ups],
                "dates": dates, "chart": chart.to_dict(show) if chart else None}
