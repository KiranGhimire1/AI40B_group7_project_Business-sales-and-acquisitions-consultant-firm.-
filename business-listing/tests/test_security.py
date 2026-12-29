"""Security tests. The database is replaced with fakes, so they do not need MySQL."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app
from config import load_secret_key
from app.controllers.auth_controller import AuthController
from app.models import User
from app.models.services.rate_limiter import RateLimiter
from app.models.utils.security import PasswordHasher
from app.models.utils.validators import Validator


class RateLimiterTest(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.limiter = RateLimiter(limit=3, window=60, clock=lambda: self.now)

    def test_blocks_after_the_limit_and_recovers(self):
        for _ in range(3):
            self.assertFalse(self.limiter.is_blocked("a"))
            self.limiter.record("a")
        self.assertTrue(self.limiter.is_blocked("a"))
        self.assertFalse(self.limiter.is_blocked("b"))
        self.now = 61
        self.assertFalse(self.limiter.is_blocked("a"))

    def test_clear(self):
        for _ in range(3):
            self.limiter.record("a")
        self.limiter.clear("a")
        self.assertFalse(self.limiter.is_blocked("a"))

    def test_memory_is_limited(self):
        with patch.object(RateLimiter, "MAX_KEYS", 5):
            for i in range(50):
                self.limiter.record(i)
        self.assertLessEqual(len(self.limiter._RateLimiter__attempts), 5)


class SecretKeyTest(unittest.TestCase):
    def test_is_random_and_remembered(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", clear=True):
            path = Path(folder) / ".secret_key"
            key = load_secret_key(path)
            self.assertGreaterEqual(len(key), 64)
            self.assertEqual(load_secret_key(path), key)
            self.assertNotEqual(load_secret_key(Path(folder) / "other"), key)


class WebSecurityTest(unittest.TestCase):
    PASSWORD = "Correct-1"
    OPEN_PAGES = {"home.index", "home.about", "auth.login", "auth.register", "listing.index", "listing.search",
                  "auth.forgot", "auth.reset", "consultant.index"}

    def setUp(self):
        self.user = User(1, "Test User", "test@example.com", PasswordHasher.hash(self.PASSWORD))
        self.client = self.new_client()
        for target, value in (("app.models.User.find_by_email", self.find_by_email),
                              ("app.models.User.find_by_id", lambda _id: self.user),
                              ("app.models.ActivityLog.record", lambda *args, **kwargs: None),
                              ("app.models.Inquiry.unread_count", lambda _id: 0)):
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def new_client(self):
        self.app = create_app()
        return self.app.test_client()

    def find_by_email(self, email):
        return self.user if email == self.user.email else None

    def sign_in(self, password, email="test@example.com", client=None):
        client = client or self.client
        page = client.get("/login").get_data(as_text=True)
        found = re.search(r'name="csrf_token" value="(\w+)"', page)
        return client.post("/login", data={"csrf_token": found[1], "email": email, "password": password})

    def test_login_is_blocked_after_five_wrong_passwords(self):
        for _ in range(5):
            self.assertEqual(self.sign_in("wrong").status_code, 401)
        self.assertEqual(self.sign_in(self.PASSWORD).status_code, 429)

    def test_correct_login_resets_the_count(self):
        for _ in range(4):
            self.sign_in("wrong")
        self.assertEqual(self.sign_in(self.PASSWORD).status_code, 302)
        other = self.app.test_client()
        self.assertEqual(self.sign_in("wrong", client=other).status_code, 401)
        self.assertEqual(self.sign_in(self.PASSWORD, client=other).status_code, 302)

    def test_unknown_email_gives_the_same_answer(self):
        known = self.sign_in("wrong").get_data(as_text=True)
        unknown = self.sign_in("wrong", email="nobody@example.com").get_data(as_text=True)
        self.assertIn("Incorrect email or password.", known)
        self.assertIn("Incorrect email or password.", unknown)

    def test_password_change_signs_out_other_devices(self):
        self.sign_in(self.PASSWORD)
        self.assertEqual(self.client.get("/profile").status_code, 200)
        self.user = User(1, "Test User", "test@example.com", PasswordHasher.hash("Different-2"))
        self.assertEqual(self.client.get("/profile").status_code, 302)

    def test_device_that_changes_the_password_stays_signed_in(self):
        self.sign_in(self.PASSWORD)
        self.client.get("/profile")
        with self.client.session_transaction() as session:
            token = session["csrf"]
        with patch("app.models.base_model.BaseModel._db"):
            reply = self.client.post("/profile/password", headers={"X-CSRF-Token": token}, json={
                "current_password": self.PASSWORD, "new_password": "Different-2",
                "confirm_password": "Different-2"})
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(self.client.get("/profile").status_code, 200)

    def test_private_pages_ask_for_a_login_first(self):
        checked = 0
        for rule in self.app.url_map.iter_rules():
            if "GET" not in rule.methods or rule.arguments or rule.endpoint in self.OPEN_PAGES:
                continue
            reply = self.client.get(rule.rule)
            self.assertEqual((reply.status_code, reply.location), (302, f"/login?next={rule.rule}"), rule.rule)
            checked += 1
        self.assertGreaterEqual(checked, 11)

    def test_login_ends_when_the_browser_is_closed(self):
        cookie = self.sign_in(self.PASSWORD).headers["Set-Cookie"]
        self.assertNotIn("Expires", cookie)
        self.assertNotIn("Max-Age", cookie)

    def test_login_ends_when_the_app_is_started_again(self):
        self.sign_in(self.PASSWORD)
        self.assertEqual(self.client.get("/profile").status_code, 200)
        self.app.config["RUN_ID"] = "another start"
        self.assertEqual(self.client.get("/profile").location, "/login?next=/profile")

    def test_form_without_a_token_is_rejected(self):
        self.assertEqual(self.client.post("/login", data={"email": "a@b.co"}).status_code, 400)

    def test_security_headers(self):
        reply = self.client.get("/")
        policy = reply.headers["Content-Security-Policy"]
        script_rule = next(rule for rule in policy.split("; ") if rule.startswith("script-src"))
        nonce = re.search(r"'nonce-([^']+)'", script_rule)[1]
        self.assertNotIn("unsafe-inline", script_rule)
        self.assertIn(f'<script nonce="{nonce}">', reply.get_data(as_text=True))
        self.assertNotIn(nonce, self.client.get("/").headers["Content-Security-Policy"])
        self.assertEqual(reply.headers["Referrer-Policy"], "strict-origin-when-cross-origin")

    def test_huge_requests_are_rejected(self):
        reply = self.client.post("/login", data={"email": "a" * 2_000_000})
        self.assertEqual(reply.status_code, 413)

    def test_redirect_after_login_stays_on_this_site(self):
        for target in ("//evil.example", "https://evil.example", "/\\evil.example", "/\t/evil.example"):
            with self.app.test_request_context("/login", query_string={"next": target}):
                self.assertIsNone(AuthController._safe_next(), target)
        with self.app.test_request_context("/login?next=/listings/2"):
            self.assertEqual(AuthController._safe_next(), "/listings/2")

    def test_password_length(self):
        self.assertIn("password", Validator._password_errors("a1" * 65))
        self.assertEqual(Validator._password_errors("a1" * 64), {})


if __name__ == "__main__":
    unittest.main()
