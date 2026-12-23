"""Tests for the sales report, stock advice and assistant. The database is replaced with fakes."""
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from app import create_app
from database.setup import FOLDER, DatabaseSetup
from models import Product, StoreReview
from services import Assistant, DemandForecaster, SalesReport, StockAdvisor
from services.assistant import Question
from utils.validators import Validator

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
            "models.Product.for_business": lambda _id: PRODUCTS,
            "models.Sale.last_day": lambda _id: TODAY,
            "models.Sale.grouped": lambda _id, start, end: ROWS if end == TODAY else [],
            "models.Sale.daily": lambda _id, start, end: [
                {"sold_on": TODAY - timedelta(days=n), "revenue": 100.0, "profit": 40.0} for n in range(3)],
            "models.Sale.weekly_units": lambda _id, end, weeks: {1: [14] * weeks, 2: [1] * weeks, 3: [7] * weeks},
            "models.Sale.weekly_ad_profit": lambda _id, start, end: {("facebook", 0): 2000.0},
            "models.AdSpend.weekly": lambda _id, start, end: [] if end != TODAY else [
                {"platform": "facebook", "weeks_ago": 0, "spend": 800.0, "clicks": 80},
                {"platform": "google", "weeks_ago": 0, "spend": 200.0, "clicks": 9}],
            "models.EmailCampaign.totals": lambda _id, start, end: {
                "campaigns": 1, "sent": 200, "delivered": 190, "opened": 95, "clicked": 19},
            "models.StoreReview.between": lambda _id, start, end: [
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
        advice = {a["product"].name: a for a in StockAdvisor(PRODUCTS, self.report.weekly_units()).advice()}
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


class AssistantTest(ReportCase):
    def topic(self, text):
        assistant = Assistant(self.report)
        topic = assistant.best_topic(Question(text, Assistant.KNOWN_WORDS, PRODUCTS))
        return type(topic).__name__

    def test_understands_different_wordings(self):
        for text, topic in {
            "what are my profits": "ProfitTopic", "whats my proffit": "ProfitTopic", "mero nafa kati bhayo": "ProfitTopic",
            "how much money did i make": "ProfitTopic", "how much from esewa": "RevenueTopic",
            "how much from emails": "RevenueTopic", "website revenue": "RevenueTopic", "and cash?": "RevenueTopic",
            "how many are already sold": "UnitsTopic", "what about printers": "UnitsTopic", "what did I spend?": "CostTopic",
            "how did customers pay": "PaymentsTopic", "where do my sales come from": "ChannelsTopic",
            "what is my roas": "AdsTopic", "are my ads working": "AdsTopic", "email deliverability rate": "EmailTopic",
            "what do customers say about my store": "ReviewsTopic", "how many are left in inventory": "StockTopic",
            "which products are selling more": "BestSellersTopic", "which product makes the most profit": "BestSellersTopic",
            "which are selling less": "SlowSellersTopic", "what should i restock": "RestockTopic",
            "which product should i stock more": "RestockTopic", "which stock should i reduce": "ReduceTopic",
            "is my business growing": "GrowthTopic", "what is the weather": "NoneType",
        }.items():
            self.assertEqual(self.topic(text), topic, text)

    def test_every_suggested_question_is_understood(self):
        for text in {*Assistant.STARTERS, *(q for t in Assistant.TOPICS for q in t.next_questions)}:
            self.assertNotEqual(self.topic(text), "NoneType", text)

    def test_every_topic_can_answer(self):
        for topic in Assistant.TOPICS:
            sentence, facts = topic.answer(Question("", Assistant.KNOWN_WORDS), self.report)
            self.assertTrue(sentence)
            self.assertTrue(all(len(fact) == 2 for fact in facts))

    def test_profit_answer_has_the_right_figure(self):
        answer = Assistant(self.report).ask("What are my profits?")
        self.assertIn("a profit of Rs 5,900", answer["text"])
        self.assertIn({"label": "Profit", "value": "Rs 2,500"}, Assistant(self.report).ask("profit from esewa")["facts"])

    def test_periods(self):
        for text, days in {"profit": 30, "profit today": 1, "last week": 7, "last 90 days": 90, "in 2 weeks": 14,
                           "this year": 365, "last 5 years": 365}.items():
            self.assertEqual(Question(text, Assistant.KNOWN_WORDS).days, days, text)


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
