"""Every page opens for everybody who may see it, in one sweep, so a broken link or template cannot hide."""
import re
import unittest
from unittest.mock import patch

from tests.live import LiveCase

SKIP = {"static", "dashboard.data", "report.download"}  # answers 404 without a business


class PagesTest(LiveCase):
    def setUp(self):
        super().setUp()
        # Home starts loading the language model, which is not what is tested here.
        quiet = patch("app.controllers.overview_controller.get_conversation_ready")
        quiet.start()
        self.addCleanup(quiet.stop)

    def addresses(self):
        for rule in self.app.url_map.iter_rules():
            if "GET" in rule.methods and not rule.arguments and rule.endpoint not in SKIP:
                yield rule.rule

    def test_every_page_opens_for_every_role(self):
        for who in (None, "seller", "buyer", "consultant", "admin"):
            browser = self.browser(who)
            for address in self.addresses():
                with self.subTest(who=who, address=address):
                    self.assertIn(browser.client.get(address).status_code, (200, 302, 400, 403))

    def test_every_link_on_the_main_pages_leads_somewhere(self):
        browser, seen = self.browser("seller"), set()
        for address in self.addresses():
            reply = browser.client.get(address)
            if reply.status_code != 200 or reply.mimetype != "text/html":
                continue
            for link in re.findall(r'(?:href|action)="(/[^"#?]*)', reply.get_data(as_text=True)):
                if link in seen or link.startswith("/static/"):
                    continue
                seen.add(link)
                with self.subTest(page=address, link=link):
                    self.assertIn(browser.client.get(link).status_code, (200, 302, 400, 405))


if __name__ == "__main__":
    unittest.main()
