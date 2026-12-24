"""Tests for the sales report, stock advice and assistant. The database is replaced with fakes."""
import json
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import numpy

from app import create_app
from app.controllers.overview_controller import OverviewController
from app.models.database.setup import FOLDER, DatabaseSetup
from app.models import Product, StoreReview
from app.models.ai.download import BIG_CHAT_FILE, CHAT_FILE, FORECAST_FILE, MEANING_FILE
from app.models.ai.graphics_card import GraphicsCard
from app.models.ai.training_questions import ENGLISH, NEPALI, ROMAN
from app.models.services import Assistant, ChronosForecaster, DemandForecaster, SalesReport, StockAdvisor
from app.models.services.assistant import Question
from app.models.services.chronos_model import ChronosModel
from app.models.services.conversation import Conversation, conversation
from app.models.services.nepali import NepaliAnswers, NepaliReader, NepaliWriter
from app.models.services.stock_advisor import best_forecaster
from app.models.services.topic_classifier import TopicClassifier
from app.models.services.translator import RomanNepali, Translator, translator
from app.models.utils.validators import Validator

TODAY = date(2026, 12, 23)
PRODUCTS = [Product(1, 1, "POS Terminal", 1000, 600, stock=10, lead_days=14),
            Product(2, 1, "Cash Drawer", 500, 300, stock=900, lead_days=14),
            Product(3, 1, "Label Printer", 400, 300, stock=60, lead_days=7),
            Product(4, 1, "Receipt Printer", 300, 200, stock=60, lead_days=7)]


def row(product_id, channel, payment, units, price, cost):
    return {"product_id": product_id, "channel": channel, "payment_method": payment, "units": units,
            "revenue": units * price, "profit": units * (price - cost)}


ROWS = [row(1, "store", "cash", 10, 1000, 600), row(1, "facebook", "esewa", 5, 1000, 600),
        row(2, "email", "khalti", 2, 500, 300), row(3, "website", "esewa", 5, 400, 300)]


class ReportCase(unittest.TestCase):
    """Gives each test a report made from the rows above: Rs 18,000 of sales and Rs 1,000 of adverts."""

    def setUp(self):
        fakes = {
            "app.models.Product.for_business": lambda _id: PRODUCTS,
            "app.models.Sale.last_day": lambda _id: TODAY,
            "app.models.Sale.grouped": lambda _id, start, end: ROWS if end == TODAY else [],
            "app.models.Sale.daily": lambda _id, start, end, **only: [
                {"sold_on": TODAY - timedelta(days=n), "revenue": 100.0, "profit": 40.0} for n in range(3)],
            "app.models.Sale.weekly_units": lambda _id, end, weeks: {1: [14] * weeks, 2: [1] * weeks, 3: [7] * weeks},
            "app.models.Sale.weekly_ad_profit": lambda _id, start, end: {("facebook", 0): 2000.0},
            "app.models.AdSpend.weekly": lambda _id, start, end: [] if end != TODAY else [
                {"platform": "facebook", "weeks_ago": 0, "spend": 800.0, "clicks": 80},
                {"platform": "google", "weeks_ago": 0, "spend": 200.0, "clicks": 9}],
            "app.models.EmailCampaign.totals": lambda _id, start, end: {
                "campaigns": 1, "sent": 200, "delivered": 190, "opened": 95, "clicked": 19},
            "app.models.StoreReview.between": lambda _id, start, end: [
                StoreReview(1, 5, "Great", TODAY), StoreReview(2, 4, "", TODAY)],
        }
        for target, fake in fakes.items():
            patcher = patch(target, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.report = SalesReport(1)


class SalesReportTest(ReportCase):
    def test_profit_is_after_goods_and_adverts(self):
        self.assertEqual(self.report.total(), {"revenue": 18000, "profit": 6900, "units": 22})
        self.assertEqual(self.report.profit, 5900)

    def test_splits_add_up_to_the_total(self):
        for parts in (self.report.payments, self.report.channels):
            self.assertEqual(sum(p["revenue"] for p in parts), 18000)
        self.assertEqual(self.report.payments[0]["name"], "Cash")

    def test_adverts(self):
        self.assertEqual(self.report.ads["roas"], 5.0)
        self.assertEqual((self.report.ads["weeks_won"], self.report.ads["weeks"]), (1, 2))

    def test_dials(self):
        dials = {d["label"]: d for d in self.report.dials()}
        self.assertEqual(len(dials), 8)
        self.assertEqual(dials["Email delivery rate"]["value"], "95%")
        self.assertEqual(dials["Store reviews"]["value"], "4.5")
        self.assertEqual(dials["ROAS"]["fill"], 100)

    def test_timeline_covers_the_period(self):
        self.assertEqual(len(self.report.timeline), 30)
        self.assertEqual(self.report.timeline[-1]["to"], "2026-12-23")
        self.assertEqual(sum(p["revenue"] for p in self.report.timeline), 300)


class StockAdvisorTest(ReportCase):
    def test_advice(self):
        advice = {a["product"].name: a for a in StockAdvisor(PRODUCTS, self.report.weekly_units(), DemandForecaster()).advice()}
        self.assertEqual(advice["POS Terminal"]["action"], "increase")
        self.assertEqual(advice["POS Terminal"]["quantity"], 92)  # 2 a day for 14 + 30 + 7 days, minus 10
        self.assertEqual(advice["Cash Drawer"]["action"], "reduce")
        self.assertEqual(advice["Label Printer"]["action"], "keep")
        self.assertEqual(advice["Receipt Printer"]["action"], "reduce")  # it has stock but does not sell

    def test_forecast_follows_growth_but_not_wildly(self):
        forecast = DemandForecaster().per_day
        self.assertAlmostEqual(forecast([7] * 26), 1.0)
        self.assertEqual(forecast([]), 0.0)
        self.assertGreater(forecast([7] * 18 + [14] * 8), 1.5)
        self.assertLess(forecast([0] * 25 + [700]), 25)


class FakeModel:
    """Stands in for the AI model: 9 forecasts of 10 units a week, and it counts how often it is asked."""
    asked = 0

    def predict(self, weeks):
        self.asked += 1
        return numpy.full((9, 64), 10.0)


class ChronosForecasterTest(unittest.TestCase):
    def test_uses_the_model_once_per_history(self):
        model = FakeModel()
        forecaster = ChronosForecaster(model)
        self.assertAlmostEqual(forecaster.per_day([3] * 20), 10 / 7)
        forecaster.per_day([3] * 20)
        self.assertEqual(model.asked, 1)

    def test_new_products_use_the_simple_maths(self):
        model = FakeModel()
        weeks = [0] * 95 + [7] * 9
        self.assertEqual(ChronosForecaster(model).per_day(weeks), DemandForecaster().per_day(weeks))
        self.assertEqual(ChronosForecaster(model).per_day([]), 0.0)
        self.assertEqual(model.asked, 0)

    def test_without_the_file_the_simple_maths_is_used(self):
        best_forecaster.cache_clear()
        self.addCleanup(best_forecaster.cache_clear)
        with patch("app.models.services.stock_advisor.FORECAST_FILE", FORECAST_FILE.parent / "missing"):
            self.assertIs(type(best_forecaster()), DemandForecaster)

    @unittest.skipUnless(FORECAST_FILE.exists(), "the model is not downloaded")
    def test_the_real_model_continues_a_pattern(self):
        days = numpy.arange(364)
        wave = 20 + 10 * numpy.sin(2 * numpy.pi * days / 7)
        forecast = ChronosModel(FORECAST_FILE).predict(wave[:300])
        self.assertEqual(forecast.shape, (9, 64))
        self.assertLess(numpy.abs(forecast[4] - wave[300:]).mean(), 1)


class AssistantTest(ReportCase):
    def setUp(self):
        super().setUp()
        self.assistant = Assistant(self.report)
        self.words_only = Assistant(self.report, TopicClassifier, lambda: None)  # as on a computer without the downloads

    def test_understands_different_wordings(self):
        for text, topic in {
            "what are my profits": "Profit", "whats my proffit": "Profit", "mero nafa kati bhayo": "Profit",
            "how much money did i make": "Profit", "how much from esewa": "Revenue",
            "how much from emails": "Revenue", "website revenue": "Revenue", "and cash?": "Revenue",
            "how many are already sold": "Units", "what about printers": "Units", "what did I spend?": "Cost",
            "how did customers pay": "Payments", "where do my sales come from": "Channels",
            "what is my roas": "Ads", "are my ads working": "Ads", "email deliverability rate": "Email",
            "what do customers say about my store": "Reviews", "how many are left in inventory": "Stock",
            "which products are selling more": "BestSellers", "which product makes the most profit": "BestSellers",
            "which are selling less": "SlowSellers", "what should i restock": "Restock",
            "which product should i stock more": "Restock", "which stock should i reduce": "Reduce",
            "is my business growing": "Growth", "what is the weather": None,
        }.items():
            self.assertEqual(self.assistant.topic_of(text), topic, text)
            self.assertEqual(self.words_only.topic_of(text), topic, text)

    def test_every_suggested_question_is_understood(self):
        for text in {*Assistant.STARTERS, *(q for t in Assistant.TOPICS for q in t.next_questions)}:
            self.assertIsNotNone(self.words_only.topic_of(text), text)
            self.assertEqual(self.assistant.topic_of(NepaliWriter.FOLLOW_UPS[text]), self.assistant.topic_of(text), text)

    def test_every_topic_can_answer(self):
        for topic in Assistant.TOPICS:
            question = Question("compare esewa and khalti" if topic.name() == "Compare" else "", Assistant.KNOWN_WORDS)
            sentence, facts = topic.answer(question, self.report)
            self.assertTrue(sentence)
            self.assertTrue(all(len(fact) == 2 for fact in facts))
            chart = topic.chart(question, self.report)
            json.dumps(chart.to_dict() if chart else None)
            nepali = NepaliAnswers(question, self.report, (sentence, facts)).write(topic.name())
            self.assertRegex(nepali, "[\u0900-\u097f]")
            self.assertNotRegex(NepaliWriter.spoken(nepali), r"\d", "figures are read out as words")

    def test_every_topic_has_training_questions(self):
        for questions in (ENGLISH, NEPALI, ROMAN):
            self.assertEqual(set(questions) - {"Other"} | {"Compare"}, {t.name() for t in Assistant.TOPICS})

    def test_understands_nepali(self):
        for text, topic in {"मेरो नाफा कति भयो": "Profit", "खल्तीबाट कति पैसा आयो": "Revenue", "मैले कुन सामान थप्नुपर्छ": "Restock",
                            "इसेवा र खल्तीको तुलना गर्नुहोस्": "Compare", "mero nafa kati bhayo": "Profit", "मौसम कस्तो छ": None}.items():
            self.assertEqual(self.words_only.topic_of(text), topic, text)
        answer = self.words_only.ask("इसेवाबाट कति नाफा भयो")
        self.assertEqual(answer["language"], "ne")
        self.assertIn("रु 2,500", answer["text"])
        self.assertIn("दुई हजार पाँच सय रुपैयाँ", answer["speech"])

    def test_remembers_the_question_before(self):
        first = self.words_only.ask("profit from esewa")
        self.assertEqual(self.words_only.ask("and khalti?", ["profit from esewa"])["facts"][0], {"label": "Profit", "value": "Rs 400"})
        self.assertEqual(self.words_only.ask("and esewa?", ["profit from esewa", "and khalti?"])["facts"], first["facts"])

    def test_comparing_draws_bars(self):
        chart = self.words_only.ask("compare esewa and khalti")["chart"]
        self.assertEqual((chart["kind"], [(i["label"], i["value"]) for i in chart["items"]]), ("bars", [("eSewa", 7000), ("Khalti", 1000)]))

    def test_profit_answer_has_the_right_figure(self):
        answer = self.words_only.ask("What are my profits?")
        self.assertIn("a profit of Rs 5,900", answer["text"])
        self.assertIn({"label": "Profit", "value": "Rs 2,500"}, self.words_only.ask("profit from esewa")["facts"])

    def test_profit_for_each_product(self):
        rows = self.report.product_profits()
        self.assertAlmostEqual(sum(r["profit"] for r in rows), self.report.profit)  # the adverts are shared out completely
        self.assertEqual([r["profit"] for r in rows], sorted(r["profit"] for r in rows))
        for text in ("can you show me how much loss we made from ads on any specific products?", "which products are losing money",
                     "profit for each product", "विज्ञापनबाट कुन सामानमा घाटा भयो"):
            self.assertEqual(self.words_only.topic_of(text), "ProductProfit", text)
        self.assertIn("estimate", self.words_only.ask("which products lost money on ads")["text"])

    def test_small_talk_goes_to_the_conversation(self):
        talk = Mock()
        talk.reply.return_value = "Not much, you?"
        assistant = Assistant(self.report, TopicClassifier, lambda: talk, "Asha")
        self.assertEqual(assistant.ask("yoyo what up", ["profit"], ["Rs 5,900"])["text"], "Not much, you?")
        talk.reply.assert_called_once_with("yoyo what up", [("profit", "Rs 5,900")], "Asha")
        self.assertIn("Rs 5,900", assistant.ask("What are my profits?")["text"])  # figures never come from the conversation
        self.assertEqual(talk.reply.call_count, 1)
        self.assertEqual(assistant.ask("and khalti?", ["profit from esewa", "haha nice"])["facts"][0]["value"], "Rs 400")
        talk.reply.return_value = None
        self.assertIn("look up in your sales", assistant.ask("yoyo what up")["text"])

    @unittest.skipUnless(MEANING_FILE.exists(), "the model is not downloaded")
    def test_tells_everyday_questions_from_business_ones(self):
        for text in ("what should I do about a rude customer?", "suggest a good movie", "I'm stressed about money"):
            self.assertIsNone(self.assistant.topic_of(text), text)

    def test_without_the_conversation_it_says_what_it_can_do(self):
        self.assertIn("only answer questions about your business", self.words_only.ask("yoyo what up")["text"])
        self.assertIn("सन्चै", self.words_only.ask("के छ खबर")["text"])
        self.assertIn("सन्चै", self.words_only.ask("k cha khabar")["text"])

    def test_periods(self):
        for text, days in {"profit": 30, "profit today": 1, "last week": 7, "last 90 days": 90, "in 2 weeks": 14,
                           "this year": 365, "last 5 years": 365}.items():
            self.assertEqual(Question(text, Assistant.KNOWN_WORDS).days, days, text)


class ConversationTest(unittest.TestCase):
    def test_finds_amounts_of_money(self):
        self.assertEqual(Conversation.amounts("You made Rs 5,900. That is 2 lakh, or रु १०."), {"5900", "2", "10"})
        self.assertEqual(Conversation.amounts("Everest is 8,849 metres high."), set())

    def test_tidies_a_reply(self):
        self.assertEqual(Conversation.tidy("**Hello** there! \U0001F600\nHow are you? I was"), "Hello there! How are you?")
        self.assertEqual(Conversation.tidy("Try: 1. Momo Magic 2. Steam House", cut_off=False), "Try: 1. Momo Magic 2. Steam House")

    def test_notices_a_repeated_reply(self):
        earlier = [("he is short tempered", "That sounds like a classic teacher drama.")]
        self.assertTrue(Conversation.repeats("That sounds like classic teacher drama!", earlier))
        self.assertFalse(Conversation.repeats("Why did the teacher wear sunglasses? His students were too bright.", earlier))

    def test_does_sums_but_makes_up_no_money(self):
        self.assertTrue(Conversation.makes_up_money("You earned Rs 5,000.", "how much did I earn?"))
        self.assertFalse(Conversation.makes_up_money("It was Rs 1,000.", "it costs 800 after 20 percent off, what was it before?"))
        self.assertFalse(Conversation.makes_up_money("Yes, Rs 500.", "really?", [("I paid Rs 500", "Good price.")]))

    def test_picks_the_model_that_fits_the_computer(self):
        choose, big, small = Conversation._Conversation__choices, BIG_CHAT_FILE, CHAT_FILE
        with patch.object(Path, "exists", return_value=True):
            self.assertEqual(choose(0, 8_300_000_000), [(big, False), (small, False)])
            self.assertEqual(choose(4_000_000_000, 16_000_000_000), [(big, True), (big, False), (small, True), (small, False)])
            self.assertEqual(choose(0, 4_000_000_000), [(small, False)])
        self.assertGreaterEqual(GraphicsCard.computer_memory(), GraphicsCard.free_memory() and 1)

    def test_only_fitting_history_is_used(self):
        tidy = OverviewController._OverviewController__earlier
        self.assertEqual(tidy([["a", "b"], *["x"] * Assistant.MEMORY, ["a"], ["a", 1], ["a" * 400, "b"]]), [])
        self.assertEqual(tidy([["a", "b" * 900]]), [("a", "b" * Assistant.LONGEST_REPLY)])
        self.assertEqual(tidy("no list"), [])

    @unittest.skipUnless(Conversation.is_ready(), "the model is not downloaded")
    def test_the_real_model_talks(self):
        talk = conversation()
        self.assertTrue(talk.reply("Hello, how are you?"))
        self.assertIn("Paris", talk.reply("What is the capital of France?"))


class TranslatorTest(unittest.TestCase):
    def test_recognises_nepali_in_english_letters(self):
        for text in ("malai bhok lagyo", "aaja ma dherai thakeko chu", "nepal ko rajdhani k ho", "timro naam k ho"):
            self.assertTrue(RomanNepali.is_it(text), text)
        for text in ("roast my teacher", "do you know nepal", "i want to go home", "what are my profits?", ""):
            self.assertFalse(RomanNepali.is_it(text), text)

    def test_writes_it_in_nepali_letters(self):
        self.assertEqual(RomanNepali.to_letters("nepal ko rajdhani k ho"), "नेपालको राजधानी के हो")
        self.assertEqual(RomanNepali.to_letters("padhai ma man lagdaina"), "पढाइमा मन लाग्दैन")
        self.assertEqual(RomanNepali.to_letters("bholi pani parcha"), "भोलि पानी पर्छ")

    def test_splits_sentences_but_not_numbers(self):
        self.assertEqual(Translator.sentences("It costs 2.5 lakh. Really? हो। ठीक"), ["It costs 2.5 lakh.", "Really?", "हो।", "ठीक"])

    @staticmethod
    def chat(text, history=(), replies=(), says="Hello there."):
        talk = Mock()
        talk.reply.return_value = says
        translate = Mock()
        translate.to_english.side_effect = lambda t: f"English of {t}"
        translate.to_nepali.side_effect = lambda t: f"Nepali of {t}"
        classifier = Mock()
        classifier.likely.return_value = {"Other": 1.0}
        report = Mock(products=[], has_data=True)
        answer = Assistant(report, lambda: classifier, lambda: talk, "Asha", lambda: translate).ask(text, history, replies)
        return answer, talk.reply

    def test_answers_in_nepali_when_asked_to(self):
        answer, reply = self.chat("roast my teacher, in Nepali")
        self.assertEqual((answer["language"], answer["text"]), ("ne", "Nepali of Hello there."))
        self.assertTrue(reply.call_args.kwargs["in_nepali"])
        self.assertNotIn("Nepali", reply.call_args.args[0].removeprefix("English of "))
        self.assertEqual(self.chat("roast my teacher")[0]["language"], "en")

    def test_understands_a_nepali_message(self):
        for text in ("मलाई भोक लाग्यो", "malai bhok lagyo"):
            answer, reply = self.chat(text)
            self.assertEqual(answer["text"], "Nepali of Hello there.")
            self.assertEqual(reply.call_args.kwargs["typed"], text)

    def test_translates_on_request(self):
        answer, reply = self.chat("translate good morning to Nepali")
        self.assertEqual(answer["text"], "Nepali of good morning")
        answer, reply = self.chat("say that in nepali", ["hi there you"], ["Good day."])
        self.assertIn("Good day.", answer["text"])
        reply.assert_not_called()

    @unittest.skipUnless(Translator.is_ready(), "the model is not downloaded")
    def test_the_real_model_translates(self):
        self.assertIn("काठमाडौ", translator().to_nepali("The capital of Nepal is Kathmandu."))
        self.assertIn("tired", translator().to_english("aaja ma dherai thakeko chu"))
        self.assertIn("Dashain", translator().to_english("दशैंमा आमालाई के उपहार दिने?"))


class NepaliTest(unittest.TestCase):
    def test_numbers_in_words(self):
        for number, words in {0: "शून्य", 45: "पैंतालीस", 451: "चार सय एकाउन्न", 105000: "एक लाख पाँच हजार"}.items():
            self.assertEqual(NepaliWriter.number(number), words)
        self.assertEqual(len(set(NepaliWriter.ONES)), 100)

    def test_finds_the_words_that_matter(self):
        for text, english in {"खल्तीबाट गत हप्ता": "khalti week", "यस सेवाबाट": "esewa", "फोन पेबाट": "fonepay", "९० दिन": "90 day"}.items():
            self.assertEqual(NepaliReader.to_english(text), english)
        self.assertFalse(NepaliReader.is_nepali("how much came from khalti"))


class PagesTest(unittest.TestCase):
    def test_new_pages_need_a_login(self):
        client = create_app().test_client()
        for page in ("/home", "/records", "/dashboard"):
            self.assertEqual(client.get(page).status_code, 302, page)
        self.assertEqual(client.post("/api/ask", json={"question": "profit"}).status_code, 401)


class RecordChecksTest(unittest.TestCase):
    def test_sale(self):
        sale = {"product_id": "1", "quantity": "2", "channel": "store", "payment_method": "esewa",
                "sold_on": date.today().isoformat()}
        self.assertEqual(Validator.sale(sale, [1], ["store"], ["esewa"]), {})
        wrong = {**sale, "product_id": "9", "quantity": "0", "sold_on": (date.today() + timedelta(days=1)).isoformat()}
        self.assertEqual(set(Validator.sale(wrong, [1], ["store"], ["esewa"])), {"product_id", "quantity", "sold_on"})

    def test_email_counts_must_get_smaller(self):
        data = {"subject": "News", "sent_on": "2026-01-01", "sent": "10", "delivered": "11", "opened": "1", "clicked": "1"}
        self.assertEqual(list(Validator.email_campaign(data)), ["delivered"])

    def test_every_new_table_is_created(self):
        statements = DatabaseSetup.statements((FOLDER / "analytics.sql").read_text(encoding="utf-8"))
        self.assertEqual(sum(s.startswith("CREATE TABLE IF NOT EXISTS") for s in statements), 5)


if __name__ == "__main__":
    unittest.main()
