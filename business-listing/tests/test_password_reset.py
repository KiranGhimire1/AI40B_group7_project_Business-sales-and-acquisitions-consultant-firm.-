"""Forgotten passwords: the link, its 30 minutes and its single use."""
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from app import create_app
from app.controllers.auth_controller import AuthController
from tests.live import LiveCase, TestConfig


class PasswordResetTest(LiveCase):
    def setUp(self):
        type(self).app = create_app(TestConfig)  # a new count of attempts for each test
        super().setUp()

    def link(self, email="sarah@bizznalatics.com"):
        """Asks for a link and returns its address, or None when nothing was sent."""
        with patch.object(AuthController, "_deliver_reset_link") as deliver:
            self.page = self.browser().post("/forgot-password", 200, email=email)
        return deliver.call_args[0][0].replace("http://localhost", "") if deliver.called else None

    def test_a_new_password_replaces_the_old_one(self):
        address = self.link()
        self.browser().get(address)
        self.browser().post(address, password="Brand-new-1", confirm_password="Brand-new-1")
        user = self.person("sarah")
        self.assertTrue(user.verify_password("Brand-new-1"))
        self.assertFalse(user.verify_password("Demo@1234"))
        self.browser().get(address, 404)
        self.browser().post(address, 404, password="Brand-new-2", confirm_password="Brand-new-2")

    def test_a_reset_signs_out_other_devices(self):
        elsewhere = self.browser("sarah")
        elsewhere.get("/profile")
        self.browser().post(self.link(), password="Brand-new-3", confirm_password="Brand-new-3")
        elsewhere.get("/profile", 302)

    def test_an_unknown_email_gets_the_same_answer(self):
        self.link()
        known = self.page
        self.assertIsNone(self.link("nobody@example.com"))
        strip = lambda page: page[page.index("<main"):page.index("</main")].split("csrf_token")[1][60:]  # noqa: E731
        self.assertEqual(strip(self.page), strip(known))

    def test_only_a_hash_is_stored(self):
        token = self.link().rsplit("/", 1)[1]
        self.assertNotIn(token, str(self.db.fetch_all("SELECT * FROM password_resets")))

    def test_an_old_link_does_not_work(self):
        address = self.link()
        self.db.execute("UPDATE password_resets SET expires_at = %s", (datetime.now() - timedelta(seconds=1),))
        self.browser().get(address, 404)

    def test_a_second_link_cancels_the_first(self):
        first, second = self.link(), self.link()
        self.browser().get(first, 404)
        self.browser().get(second)

    def test_bad_input_changes_nothing(self):
        address = self.link()
        self.browser().post(address, 400, password="short", confirm_password="short")
        self.browser().post(address, 400, password="Brand-new-4", confirm_password="different-4")
        self.browser().post(address, 400, token=False, password="Brand-new-4", confirm_password="Brand-new-4")
        self.browser().get(address)
        self.browser().post("/forgot-password", 400, email="not an email")

    def test_too_many_requests_are_refused(self):
        for _ in range(5):
            self.link()
        self.browser().post("/forgot-password", 429, email="sarah@bizznalatics.com")


if __name__ == "__main__":
    unittest.main()
