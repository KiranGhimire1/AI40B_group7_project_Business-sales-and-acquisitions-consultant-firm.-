import json
import re
import unittest
from unittest.mock import patch

from app.models.services import PageTranslator
from tests.live import LiveCase


class TranslatorTest(unittest.TestCase):
    def setUp(self):
        self.translator = PageTranslator()

    def test_numbers_and_names_keep_their_place(self):
        for english, nepali in (("Dashboard", "ड्यासबोर्ड"), ("  Price \n", "  मूल्य \n"), ("Rs 2.5 L", "रु 2.5 लाख"),
                                ("12 businesses found", "12 व्यवसाय भेटियो"), ("5 Jan 2026", "5 जनवरी 2026"),
                                ("Desk Phone (5 left)", "Desk Phone (5 बाँकी)"),
                                ("Payments | Bizznalatics", "भुक्तानीहरू | Bizznalatics"),
                                ("Nobody wrote this down (yet)", "Nobody wrote this down (yet)"), ("@units", "@units")):
            with self.subTest(english=english):
                self.assertEqual(self.translator.text(english), nepali)

    def test_only_words_people_read_are_changed(self):
        page = ('<h1 title="Price">Price</h1><script>"Price"</script><textarea title="Price">Price</textarea><input value="Price" '
                'placeholder="Price"><p translate="no">Price <b>Price</b><p>Price</p></p><i>Price</i>')
        self.assertEqual(self.translator.page(page),
                         '<h1 title="मूल्य">मूल्य</h1><script>"Price"</script><textarea title="मूल्य">Price</textarea><input value="Price" '
                         'placeholder="मूल्य"><p translate="no">Price <b>Price</b><p>Price</p></p><i>मूल्य</i>')

    def test_a_translation_keeps_every_number_and_stays_escaped(self):
        for english, nepali in self.translator.words.items():
            if english != "@units":
                self.assertEqual(english.count("#"), nepali.count("#"), english)
        with patch.dict(self.translator.words, {"Price": "<b>&"}):
            self.assertEqual(self.translator.page("<p>Price</p>"), "<p>&lt;b&gt;&amp;</p>")


class PreferenceTest(LiveCase):
    def setUp(self):
        super().setUp()
        quiet = patch("app.controllers.overview_controller.get_conversation_ready")
        quiet.start()
        self.addCleanup(quiet.stop)

    def test_dark_and_english_are_the_default(self):
        page = self.browser().get("/about")
        self.assertIn('<html lang="en" data-theme="dark">', page)
        self.assertNotIn("nepali.js", page)

    def test_the_choice_is_kept_and_leads_back_to_the_page(self):
        browser = self.browser()
        self.assertEqual(browser.post("/preferences", theme="light", next="/consultants?skill=tax"), "/consultants?skill=tax")
        browser.post("/preferences", lang="ne", next="/about")
        for address in ("/about", "/login", "/"):
            self.assertIn('<html lang="ne" data-theme="light">', browser.get(address), address)

    def test_strange_values_and_other_sites_are_ignored(self):
        browser = self.browser()
        self.assertEqual(browser.post("/preferences", theme="pink", lang="xx", next="//evil.example"), "/")
        self.assertIn('<html lang="en" data-theme="dark">', browser.get("/about"))

    def test_the_token_is_checked(self):
        self.assertEqual(self.browser().client.post("/preferences", data={"theme": "light"}).status_code, 400)

    def test_the_pages_are_in_nepali_for_every_role(self):
        for who in ("seller", "buyer", "consultant", "admin"):
            browser = self.browser(who)
            browser.post("/preferences", lang="ne", next="/")
            for rule in self.app.url_map.iter_rules():
                if "GET" not in rule.methods or rule.arguments or rule.endpoint in ("static", "home.index"):
                    continue
                reply = browser.client.get(rule.rule)
                if reply.status_code != 200 or reply.mimetype != "text/html":
                    continue
                with self.subTest(who=who, address=rule.rule):
                    page = reply.get_data(as_text=True)
                    title = re.search("<h1[^>]*>(.*?)</h1>", page, re.S)[1]
                    self.assertRegex(title, "[\u0900-\u097f]")
                    self.assertRegex(re.search("<title>(.*?)</title>", page)[1], "[\u0900-\u097f]")

    def test_words_of_people_stay_as_they_wrote_them(self):
        browser = self.browser("seller")
        browser.post("/preferences", lang="ne", next="/")
        browser.post("/support", subject="Dashboard", category="account", body="Dashboard Dashboard")
        page = browser.get("/support")
        self.assertRegex(page, r'translate="no"[^>]*>\s*(<[^>]*>\s*)*Dashboard')

    def test_the_suggested_questions_are_asked_in_the_language_of_the_page(self):
        from app.models.services import Assistant
        browser = self.browser("seller")
        browser.post("/preferences", lang="ne", next="/")
        chips = re.findall('data-ask>(.*?)</button>', browser.get("/home"))
        self.assertEqual(len(chips), len(Assistant.STARTERS))
        for chip in chips:
            self.assertRegex(chip, "[\u0900-\u097f]")

    def test_json_stays_english_for_the_scripts(self):
        browser = self.browser("seller")
        browser.post("/preferences", lang="ne", next="/")
        self.assertIn("ok", json.loads(browser.client.get("/api/dashboard").get_data(as_text=True)))


if __name__ == "__main__":
    unittest.main()
