"""BIZZANALYTICS - Comprehensive Quality Assurance Suite

Run from the project root:
    python -m unittest tests.test_quality_suite -v

This suite deliberately avoids a live MySQL dependency. Database boundaries are
mocked for unit/route tests; the separate tests/test_app.py remains the optional
MySQL integration suite and uses a disposable flask_crud_test database.
"""
from __future__ import annotations

import unittest
from unittest.mock import patch, MagicMock

from app import create_app
from app.models.user import User
from app.models.validator import (
    NameValidator, EmailValidator, PasswordValidator, PhoneValidator,
    TextValidator, ChoiceValidator, MoneyValidator,
)
from app.controllers.base_controller import BaseController
from app.models.base_model import BaseModel


class TestValidationEngine(unittest.TestCase):
    """Boundary, malformed-input and normal-path tests for every validator."""

    def test_name_accepts_minimum_length(self):
        self.assertIsNone(NameValidator().check("Al"))

    def test_name_accepts_maximum_length(self):
        self.assertIsNone(NameValidator().check("A" * 80))

    def test_name_rejects_one_character(self):
        self.assertIsNotNone(NameValidator().check("A"))

    def test_name_rejects_overlong_value(self):
        self.assertIsNotNone(NameValidator().check("A" * 81))

    def test_email_accepts_normal_address(self):
        self.assertIsNone(EmailValidator().check("buyer@example.com"))

    def test_email_rejects_missing_at_symbol(self):
        self.assertIsNotNone(EmailValidator().check("buyer.example.com"))

    def test_email_rejects_missing_domain_suffix(self):
        self.assertIsNotNone(EmailValidator().check("buyer@example"))

    def test_email_rejects_whitespace(self):
        self.assertIsNotNone(EmailValidator().check("buyer @example.com"))

    def test_email_rejects_overlong_address(self):
        self.assertIsNotNone(EmailValidator().check("a" * 90 + "@example.com"))

    def test_password_accepts_letter_and_number(self):
        self.assertIsNone(PasswordValidator().check("secure123"))

    def test_password_rejects_short_value(self):
        self.assertIsNotNone(PasswordValidator().check("ab123"))

    def test_password_rejects_letters_only(self):
        self.assertIsNotNone(PasswordValidator().check("abcdefgh"))

    def test_password_rejects_digits_only(self):
        self.assertIsNotNone(PasswordValidator().check("12345678"))

    def test_phone_allows_empty_optional_value(self):
        self.assertIsNone(PhoneValidator().check(""))

    def test_phone_accepts_international_format(self):
        self.assertIsNone(PhoneValidator().check("+977 981-234-5678"))

    def test_phone_rejects_letters(self):
        self.assertIsNotNone(PhoneValidator().check("call-me-now"))

    def test_text_accepts_limit(self):
        self.assertIsNone(TextValidator("Company", 5).check("ABCDE"))

    def test_text_rejects_over_limit(self):
        self.assertIsNotNone(TextValidator("Company", 5).check("ABCDEF"))

    def test_choice_accepts_allowed_value(self):
        self.assertIsNone(ChoiceValidator("role", ("buyer", "seller"), True).check("buyer"))

    def test_choice_rejects_unknown_value(self):
        self.assertIsNotNone(ChoiceValidator("role", ("buyer", "seller"), True).check("admin"))

    def test_required_choice_rejects_empty_value(self):
        self.assertIsNotNone(ChoiceValidator("role", ("buyer",), True).check(""))

    def test_optional_choice_accepts_empty_value(self):
        self.assertIsNone(ChoiceValidator("role", ("buyer",), False).check(""))

    def test_money_accepts_commas_and_decimals(self):
        self.assertIsNone(MoneyValidator("Price").check("1,250.50"))

    def test_money_accepts_zero(self):
        self.assertIsNone(MoneyValidator("Price").check("0"))

    def test_money_rejects_negative(self):
        self.assertIsNotNone(MoneyValidator("Price").check("-10"))

    def test_money_rejects_non_numeric(self):
        self.assertIsNotNone(MoneyValidator("Price").check("ten thousand"))

    def test_money_rejects_infinity_and_nan(self):
        validator = MoneyValidator("Price")
        self.assertIsNotNone(validator.check("NaN"))
        self.assertIsNotNone(validator.check("inf"))

    def test_money_rejects_unreasonable_upper_bound(self):
        self.assertIsNotNone(MoneyValidator("Price").check("1000000000001"))


class TestUserDomainModel(unittest.TestCase):
    """Password handling, encapsulation and small domain behaviours."""

    def test_password_is_stored_as_hash_not_plain_text(self):
        user = User("Test User", "user@test.com", "secret123", "buyer")
        self.assertNotIn("secret123", repr(user.__dict__))
        self.assertTrue(user.check_password("secret123"))

    def test_password_verification_rejects_wrong_password(self):
        user = User("Test User", "user@test.com", "secret123", "buyer")
        self.assertFalse(user.check_password("incorrect123"))

    def test_password_unset_returns_false(self):
        self.assertFalse(User().check_password("anything123"))

    def test_password_can_be_changed(self):
        user = User("Test User", "user@test.com", "secret123", "buyer")
        user.set_password("newsecret456")
        self.assertFalse(user.check_password("secret123"))
        self.assertTrue(user.check_password("newsecret456"))

    def test_user_default_role_is_buyer(self):
        self.assertEqual(User().role, "buyer")

    def test_user_profile_defaults_are_safe_empty_strings(self):
        user = User()
        self.assertEqual(user.company, "")
        self.assertEqual(user.phone, "")
        self.assertEqual(user.location, "")
        self.assertEqual(user.bio, "")

    def test_user_initials_for_two_names(self):
        user = User("Samikshya Gautam", "s@test.com", "secure123")
        self.assertEqual(user.initials(), "SG")

    def test_user_initials_for_single_name(self):
        user = User("Samikshya", "s@test.com", "secure123")
        self.assertEqual(user.initials(), "S")

    def test_user_initials_are_uppercase(self):
        user = User("john doe", "j@test.com", "secure123")
        self.assertEqual(user.initials(), "JD")


class TestBaseControllerUtilities(unittest.TestCase):

    def test_safe_next_accepts_local_path(self):
        self.assertEqual(BaseController.safe_next("/profile", "/dashboard"), "/profile")

    def test_safe_next_rejects_external_url(self):
        self.assertEqual(BaseController.safe_next("https://evil.example", "/dashboard"), "/dashboard")

    def test_safe_next_rejects_protocol_relative_url(self):
        self.assertEqual(BaseController.safe_next("//evil.example", "/dashboard"), "/dashboard")

    def test_safe_next_uses_default_for_empty_value(self):
        self.assertEqual(BaseController.safe_next("", "/dashboard"), "/dashboard")

    def test_to_decimal_accepts_thousands_separator(self):
        self.assertEqual(BaseController.to_decimal("1,250.50"), 1250.50)

    def test_to_decimal_returns_none_for_empty_input(self):
        self.assertIsNone(BaseController.to_decimal(""))

    def test_to_decimal_rejects_negative_value(self):
        self.assertIsNone(BaseController.to_decimal("-1"))

    def test_to_decimal_rejects_invalid_value(self):
        self.assertIsNone(BaseController.to_decimal("not-money"))

    def test_to_decimal_rejects_nan(self):
        self.assertIsNone(BaseController.to_decimal("NaN"))

    def test_money_short_handles_none(self):
        self.assertEqual(BaseController.money_short(None), "N/A")

    def test_money_short_formats_thousands(self):
        self.assertEqual(BaseController.money_short(850000), "$850k")

    def test_money_short_formats_millions(self):
        self.assertEqual(BaseController.money_short(1250000), "$1.3M")


class TestApplicationRoutesAndSecurity(unittest.TestCase):
    """Flask route, response, CSRF and authentication behaviour without MySQL."""

    @classmethod
    def setUpClass(cls):
        cls.create_tables_patch = patch("app.models.database.Database.create_tables")
        cls.create_tables_patch.start()
        cls.app = create_app()
        cls.app.config.update(TESTING=True, SECRET_KEY="qa-suite-secret-key")
        cls.create_tables_patch.stop()

    def setUp(self):
        self.find_user_patch = patch(
            "app.models.user_session.UserSession.find_user",
            return_value=None
        )
        self.find_user_mock = self.find_user_patch.start()
        self.client = self.app.test_client()

    def tearDown(self):
        self.find_user_patch.stop()

    def add_csrf(self):
        with self.client.session_transaction() as session:
            session["csrf"] = "qa-csrf-token"

    def post(self, path, **data):
        self.add_csrf()
        return self.client.post(path, data={"csrf_token": "qa-csrf-token", **data})

    def test_home_page_returns_success(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_about_page_returns_success(self):
        self.assertEqual(self.client.get("/about").status_code, 200)

    def test_help_page_returns_success(self):
        self.assertEqual(self.client.get("/help").status_code, 200)

    def test_contact_page_get_returns_success(self):
        self.assertEqual(self.client.get("/contact").status_code, 200)

    def test_login_page_returns_success(self):
        self.assertEqual(self.client.get("/login").status_code, 200)

    def test_register_page_returns_success(self):
        self.assertEqual(self.client.get("/register").status_code, 200)

    def test_contact_form_rejects_missing_fields(self):
        response = self.client.post("/contact", data={"name": "", "email": "", "message": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please fill in your name", response.data)

    def test_contact_form_accepts_complete_message_without_claiming_storage(self):
        response = self.client.post("/contact", data={
            "name": "QA User", "email": "qa@example.com", "message": "Testing contact form"
        })
        self.assertEqual(response.status_code, 302)

    def test_login_rejects_empty_credentials(self):
        response = self.client.post("/login", data={"email": "", "password": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please enter your email and password", response.data)

    @patch.object(User, "load_by_email", return_value=False)
    def test_login_rejects_unknown_email(self, _mock_load):
        response = self.client.post("/login", data={"email": "unknown@example.com", "password": "valid123"})
        self.assertEqual(response.status_code, 401)
        self.assertIn(b"Email or password is incorrect", response.data)

    @patch("app.controllers.base_controller.UserSession.create", return_value="qa-session-token")
    @patch.object(User, "load_by_email", autospec=True)
    def test_valid_user_login_creates_session_and_redirects(self, mock_load, mock_create):
        def populate(user, email):
            user.id = 42
            user.name = "QA Buyer"
            user.role = "buyer"
            user.set_password("secure123")
            return True

        mock_load.side_effect = populate
        response = self.client.post("/login", data={"email": "BUYER@example.com", "password": "secure123"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard", response.location)
        mock_create.assert_called_once_with(42)

        with self.client.session_transaction() as session:
            self.assertEqual(session["user_id"], 42)
            self.assertEqual(session["role"], "buyer")
            self.assertTrue(session.get("token"))

    @patch.object(User, "load_by_email", autospec=True)
    def test_valid_email_with_wrong_password_is_rejected(self, mock_load):
        def populate(user, email):
            user.id = 43
            user.name = "QA Buyer"
            user.role = "buyer"
            user.set_password("correct123")
            return True

        mock_load.side_effect = populate
        response = self.client.post("/login", data={"email": "buyer@example.com", "password": "wrong123"})
        self.assertEqual(response.status_code, 401)

        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    @patch("app.controllers.base_controller.UserSession.create", return_value="qa-session-token")
    @patch.object(User, "load_by_email", autospec=True)
    def test_login_email_is_normalised_to_lowercase(self, mock_load, _mock_create):
        def populate(user, email):
            self.assertEqual(email, "buyer@example.com")
            user.id, user.name, user.role = 44, "QA Buyer", "buyer"
            user.set_password("secure123")
            return True

        mock_load.side_effect = populate
        response = self.client.post("/login", data={"email": "BUYER@EXAMPLE.COM", "password": "secure123"})
        self.assertEqual(response.status_code, 302)

    @patch.object(User, "load_by_email", side_effect=RuntimeError("simulated database outage"))
    def test_login_returns_service_unavailable_on_database_failure(self, _mock_load):
        response = self.client.post("/login", data={"email": "qa@example.com", "password": "valid123"})
        self.assertEqual(response.status_code, 503)

    def test_private_dashboard_redirects_guest_to_login(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_private_profile_redirects_guest_to_login(self):
        response = self.client.get("/profile")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_private_matching_redirects_guest_to_login(self):
        response = self.client.get("/matching")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_private_business_browse_redirects_guest_to_login(self):
        response = self.client.get("/businesses")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_logout_rejects_missing_csrf_when_logged_in(self):
        authenticated_user = {
            "id": 7,
            "name": "QA Buyer",
            "email": "qa@example.com",
            "role": "buyer",
            "avatar": None,
            "session_id": 1,
        }

        self.find_user_mock.return_value = authenticated_user

        with self.client.session_transaction() as session:
            session["user_id"] = 7
            session["role"] = "buyer"
            session["token"] = "fake-session-token"
            session["csrf"] = "qa-csrf-token"

        response = self.client.post("/logout")

        self.assertEqual(response.status_code, 403)

    def test_logout_route_does_not_accept_get(self):
        response = self.client.get("/logout")
        self.assertEqual(response.status_code, 405)

    def test_logout_all_requires_login(self):
        response = self.client.post("/logout/all", data={"csrf_token": "anything"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_html_responses_are_not_cached(self):
        response = self.client.get("/about")
        self.assertIn("no-store", response.headers.get("Cache-Control", ""))

    def test_unknown_route_returns_404(self):
        self.assertEqual(self.client.get("/route-that-does-not-exist").status_code, 404)

    def test_route_methods_reject_wrong_http_method(self):
        self.assertEqual(self.client.put("/login").status_code, 405)

    def test_register_rejects_missing_required_fields(self):
        response = self.client.post("/register", data={"name": "", "email": "", "password": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please fill in all the fields", response.data)

    def test_register_rejects_password_confirmation_mismatch(self):
        response = self.client.post("/register", data={
            "name": "QA Person", "email": "qa@example.com", "role": "buyer",
            "password": "secure123", "confirm_password": "different123"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Passwords do not match", response.data)

    def test_register_rejects_invalid_role(self):
        response = self.client.post("/register", data={
            "name": "QA Person", "email": "qa@example.com", "role": "superuser",
            "password": "secure123", "confirm_password": "secure123"
        })
        self.assertEqual(response.status_code, 200)

    def test_register_rejects_invalid_email(self):
        response = self.client.post("/register", data={
            "name": "QA Person", "email": "not-an-email", "role": "buyer",
            "password": "secure123", "confirm_password": "secure123"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Enter a valid email address", response.data)

    def test_register_rejects_weak_password(self):
        response = self.client.post("/register", data={
            "name": "QA Person", "email": "qa@example.com", "role": "buyer",
            "password": "weakpass", "confirm_password": "weakpass"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Password must be at least 8 characters", response.data)

    @patch.object(User, "email_exists", return_value=True)
    def test_register_rejects_duplicate_email(self, _mock_exists):
        response = self.client.post("/register", data={
            "name": "QA Person", "email": "qa@example.com", "role": "buyer",
            "password": "secure123", "confirm_password": "secure123"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"already exists", response.data)

    def test_profile_photo_upload_requires_post(self):
        self.assertEqual(self.client.get("/profile/photo").status_code, 405)

    def test_preferences_clear_requires_post(self):
        self.assertEqual(self.client.get("/matching/preferences/clear").status_code, 405)

    def test_dashboard_template_uses_shared_responsive_layout(self):
        from pathlib import Path

        project = Path(__file__).resolve().parents[1]
        templates = project / "app" / "templates"
        dashboard = (templates / "dashboard.html").read_text(encoding="utf-8")
        stylesheet = (
            project / "app" / "static" / "CSS" / "style.css"
        ).read_text(encoding="utf-8")

        # Dashboard should extend the shared base template.
        self.assertIn('{% extends "base.html" %}', dashboard)

        # Shared stylesheet should contain responsive layout rules.
        self.assertIn("@media", stylesheet)

        # Dashboard should use the shared template macros.
        self.assertIn("stat_card", dashboard)
        self.assertIn("score_ring", dashboard)


class TestTestSuiteArchitecture(unittest.TestCase):

    def test_base_model_is_abstract(self):
        with self.assertRaises(TypeError):
            BaseModel()

    def test_quality_suite_uses_mocked_database_boundary(self):
        from pathlib import Path
        source = Path(__file__).read_text(encoding="utf-8")
        self.assertIn('patch("app.models.database.Database.create_tables")', source)
        self.assertIn('patch("app.models.user_session.UserSession.find_user"', source)


if __name__ == "__main__":
    unittest.main(verbosity=2)