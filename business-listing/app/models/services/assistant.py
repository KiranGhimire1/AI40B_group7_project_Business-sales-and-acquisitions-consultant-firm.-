"""Answers questions about the business, such as "what are my profits?".

1. Question reads the words: which days, and which product, channel or payment method. Nepali words are
   turned into the English ones first (NepaliReader).
2. TopicClassifier, which we trained, says which topic the question is about. Strong words count as well.
3. The Topic works out the answer and the chart from SalesReport, and NepaliAnswers puts it in Nepali.
4. Anything else is small talk. Conversation, a language model, answers it without seeing any sales. It thinks in
   English, and Translator puts Nepali messages into English and its replies into Nepali.
The figures of the business never come from an AI model, so nothing can be made up, and nothing leaves this computer.
"""
import re

from app.models.services.conversation import conversation
from app.models.services.nepali import NepaliAnswers, NepaliReader, NepaliSmallTalk, NepaliWriter
from app.models.services.question import Question
from app.models.services.topic_classifier import topic_classifier
from app.models.services.topics import (AdsTopic, AdviceTopic, BestSellersTopic, ChannelsTopic, CompareTopic, CostTopic, EmailTopic,
                             ForecastTopic, GrowthTopic, PaymentsTopic, ProductProfitTopic, ProfitTopic, ReduceTopic, RestockTopic,
                             RevenueTopic, ReviewsTopic, SlowSellersTopic, StockTopic, TrendTopic, UnitsTopic, WhyTopic)
from app.models.services.translator import RomanNepali, translator
from app.models.utils.formatting import Money


class Assistant:
    """Picks the topic that fits a question best and lets it answer (polymorphism)."""

    TOPICS = (ProfitTopic(), RevenueTopic(), UnitsTopic(), CostTopic(), PaymentsTopic(), ChannelsTopic(), AdsTopic(),
              EmailTopic(), ReviewsTopic(), StockTopic(), BestSellersTopic(), SlowSellersTopic(), ProductProfitTopic(), RestockTopic(),
              ReduceTopic(), GrowthTopic(), TrendTopic(), CompareTopic(), ForecastTopic(), WhyTopic(), AdviceTopic())
    STARTERS = ("What are my profits?", "What should I restock?", "Compare eSewa and Khalti", "What will I sell next month?")
    GREETINGS = {"hi", "hello", "hey", "namaste", "नमस्ते", "नमस्कार"}
    THANKS = {"thanks", "thank", "dhanyabad", "धन्यवाद"}
    FOLLOWING = ("and ", "what about", "how about", "also ", "same for", "but ", "ani ", "अनि ", "र ")
    JUST_TALK = "Just chatting. I can get facts wrong, so check anything important."
    JUST_TALK_NEPALI = "यो गफ मात्र हो। मबाट गल्ती हुन सक्छ, महत्त्वपूर्ण कुरा जाँच्नुहोस्।"
    IN_NEPALI = re.compile(r"[\s,.]*\b(?:in|into|to) nepali(?: (?:language|please|pls))*\b|[\s,.]*\bnepali (?:ma|maa)(?: (?:bhana|vana|deu))*\b", re.IGNORECASE)
    TRANSLATE = re.compile(r"^(?:please )?(?:translate|say|how (?:do|to|can) (?:i |you )?say)\s*:?\s+(.+)$", re.IGNORECASE)
    THE_LAST_ONE = re.compile(r"^(?:please|now|can you|say|tell|write|give|translate|repeat|me|it|that|this|the|same|thing|again|answer|reply|\W)*$", re.IGNORECASE)
    CHATTING = 0.45  # how sure the classifier must be that a message is just talk
    CHATTING_NEPALI = 0.5  # the same for a Nepali message that was translated
    STRONG_WORDS = 3        # points from words that are enough on their own
    LIKELY = 0.25           # below this chance the classifier is only guessing
    CLASSIFIER_POINTS = 12  # for a chance of 100%, next to 3 to 8 for a strong word
    MAX_LENGTH = 300
    LONGEST_REPLY = 700     # characters of an earlier answer it looks back on
    MEMORY = 8              # earlier questions it takes into account

    KNOWN_WORDS = {word for topic in TOPICS for phrase in topic.words for word in phrase.split()}.union(
        *Question.CHANNELS.values(), *Question.PAYMENTS.values(), Question.PERIODS, Question.MONTHS, Question.METRICS["units"])

    def __init__(self, report, classifier=topic_classifier, talk=conversation, name="the owner", translate=translator):
        """talk: gives the Conversation, or None on a computer without it. name: who is asking.
        translate: gives the Translator, or None."""
        self.__report = report
        self.__classifier = classifier()
        self.__talk = talk
        self.__name = name
        self.__translate = translate

    @staticmethod
    def warm_up():
        """Loads the models in advance, so the first question is not slow."""
        topic_classifier().likely("hello", "en")

    # ---------- understanding ----------
    def __chance_of_chat(self, text):
        """(chance that a Nepali message is just talk, whether that is likelier than any topic), judged from its English."""
        translate = self.__translate()
        chance = self.__classifier.likely(translate.to_english(text), "en") if translate else {}
        chat = chance.get("Other", 0)
        return chat, bool(chance) and chat == max(chance.values())

    def __best_topic(self, text, question, language):
        """The topic of this question on its own, or None."""
        chance = self.__classifier.likely(text, language)
        # A Nepali question has only been translated in part, so its words say little. Comparisons are the exception.
        words = {t: t.score(question) if language == "en" or isinstance(t, CompareTopic) else 0 for t in self.TOPICS}
        if language == "en" and question.filters and max(words.values()) < self.STRONG_WORDS and text.lower().startswith(self.FOLLOWING):
            return None  # "what about printers?" names a part, not a topic
        if language == "ne" and self.__chance_of_chat(text)[0] >= self.CHATTING_NEPALI:
            return None
        corrected = self.__classifier.likely(question.text, language)  # the same message without typing mistakes
        if not question.filters and (chance.get("Other", 0) + corrected.get("Other", 0)) / 2 >= self.CHATTING:
            return None  # "what should I do about a rude customer?" has strong words, but is not about the figures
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
        if topic is None and question.filters and not (language == "ne" and self.__chance_of_chat(text)[1]):  # "what about laptops?" with nothing asked before
            kind = UnitsTopic if question.products else RevenueTopic
            topic = next(t for t in self.TOPICS if isinstance(t, kind))
        return question, topic, language

    def topic_of(self, text):
        """The name of the topic a question is about, or None. For the tests."""
        topic = self.__read(text, None)[1]
        return topic.name() if topic else None

    # ---------- answering ----------
    def __chat(self, text, wants_nepali, earlier):
        """(language, reply) from the conversation model, or None if this computer cannot chat in that language.
        text: what the owner wrote, without "in Nepali"."""
        talk, translate = self.__talk(), self.__translate()
        spoke_nepali = NepaliReader.is_nepali(text) or RomanNepali.is_it(text)
        if not talk or not translate or not (wants_nepali or spoke_nepali):
            return None
        if wants_nepali and not spoke_nepali:
            if self.THE_LAST_ONE.match(text) and earlier:  # "say that in Nepali"
                return "ne", translate.to_nepali(translate.to_english(earlier[-1][1]))
            asked = self.TRANSLATE.match(text)
            if asked:  # "translate good morning to Nepali"
                return "ne", translate.to_nepali(asked[1].strip("\"' "))
        earlier = [(translate.to_english(said), translate.to_english(answered)) for said, answered in earlier]
        english = translate.to_english(text)
        answer = talk.reply(english, earlier, self.__name, typed=text if spoke_nepali else "", in_nepali=True)
        return "ne", translate.to_nepali(answer) if answer else NepaliAnswers.ONLY_BUSINESS

    def __small_talk(self, text, language, earlier):
        words = set(re.findall(r"[^\s?.,!।]+", text.lower()))
        short = len(words) <= 2
        if language == "ne":
            return (NepaliAnswers.HELLO if short and words & self.GREETINGS else
                    NepaliAnswers.WELCOME if words & self.THANKS else NepaliSmallTalk.reply(text) or (
                        NepaliSmallTalk.OTHER if self.__talk() else NepaliAnswers.ONLY_BUSINESS))
        talk = self.__talk()
        if talk:
            return talk.reply(text, earlier, self.__name) or (
                "I only give figures that I can look up in your sales. Ask for one directly, for example: What are my profits?")
        if words & self.GREETINGS:
            return "Hello! Ask me anything about your business."
        if words & self.THANKS:
            return "You are welcome. Anything else you want to know?"
        return ("I can only answer questions about your business: profit, sales, payments, adverts, emails, "
                "store reviews, products and stock. Try one of these.")

    def ask(self, text, history=(), replies=()):
        """history: the questions asked just before this one, oldest first. replies: what was answered to each."""
        typed, text = text, self.IN_NEPALI.sub("", text).strip(" ,.")
        wants_nepali = text != typed.strip(" ,.")
        nepali = wants_nepali or NepaliReader.is_nepali(text)
        language = "ne" if nepali else "en"
        understood = None
        for asked in (*history[-self.MEMORY:], text):
            read = self.__read(asked, understood)
            if read[1] or asked is text:  # small talk in between does not make it forget what was asked
                understood = read
        question, topic, _ = understood
        words = set(re.findall(r"[^\s?.,!।]+", text.lower()))
        if topic is None or len(words) <= 2 and words & (self.GREETINGS | self.THANKS):
            chat = list(zip(history, replies))[-self.MEMORY:]
            polite = len(words) <= 2 and words & (self.GREETINGS | self.THANKS)
            answered = None if polite else self.__chat(text, wants_nepali, chat)
            if answered:
                return self.__reply(*answered, follow_ups=self.STARTERS, dates=self.JUST_TALK_NEPALI)
            roman = None if nepali else NepaliSmallTalk.from_roman(text)
            if roman:
                return self.__reply("ne", NepaliSmallTalk.reply(roman), follow_ups=self.STARTERS)
            return self.__reply(language, self.__small_talk(text, language, chat),
                                follow_ups=self.STARTERS, dates=self.JUST_TALK if language == "en" and self.__talk() else "")
        if not self.__report.has_data:
            return self.__reply(language, NepaliAnswers.NO_SALES if nepali else
                                "I cannot see any sales yet. Add your products and sales on the Sales & Stock page, then ask me again.")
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
