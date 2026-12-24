"""Checks on the HTML templates."""
import unittest
from pathlib import Path

TEMPLATES = Path(__file__).parent.parent / "app" / "templates"


class ScriptsTest(unittest.TestCase):
    def test_pages_do_not_load_a_base_script_again(self):
        """Loaded twice, listings.js saves and un-saves a listing with one click."""
        for page in TEMPLATES.rglob("*.html"):
            if page.name != "base.html":
                self.assertNotIn("JS/listings.js", page.read_text(encoding="utf-8"), page.name)



class PasswordToggleAccessibilityTest(unittest.TestCase):
    def test_password_toggles_name_the_controlled_field(self):
        targets = {
            "login.html": "password",
            "register.html": "password",
            "profile.html": "new_password",
        }
        for page, target in targets.items():
            with self.subTest(page=page):
                markup = (TEMPLATES / page).read_text(encoding="utf-8")
                self.assertIn(f'id="{target}"', markup)
                self.assertIn(f'data-toggle-password="{target}"', markup)
                self.assertIn(f'aria-controls="{target}"', markup)
                self.assertIn('aria-label="Show password"', markup)

    def test_toggle_updates_its_accessible_name_when_visibility_changes(self):
        script = (TEMPLATES.parent / "static" / "JS" / "app.js").read_text(encoding="utf-8")
        self.assertIn(
            'btn.setAttribute("aria-label", show ? "Hide password" : "Show password");',
            script,
        )

if __name__ == "__main__":
    unittest.main()

class RegistrationValidationAccessibilityTest(unittest.TestCase):
    def test_validation_messages_are_associated_with_registration_fields(self):
        markup = (TEMPLATES / "register.html").read_text(encoding="utf-8")
        fields = (
            "full_name",
            "email",
            "role",
            "password",
            "confirm_password",
        )

        for field in fields:
            with self.subTest(field=field):
                error_id = f"{field}-error"
                self.assertIn(f'id="{field}"', markup)
                self.assertIn('aria-invalid="{{', markup)
                self.assertIn(f'aria-describedby="{error_id}"', markup)
                self.assertIn(f'id="{error_id}" role="alert"', markup)
                self.assertIn(f"errors.get('{field}')", markup)


class AjaxValidationAccessibilityTest(unittest.TestCase):
    def test_ajax_validation_updates_accessible_error_states(self):
        script = (
            TEMPLATES.parent / "static" / "JS" / "app.js"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'input.setAttribute("aria-invalid", "true")',
            script,
        )
        self.assertIn(
            'input.setAttribute("aria-invalid", "false")',
            script,
        )
        self.assertIn(
            'input.setAttribute(',
            script,
        )
        self.assertIn(
            '"aria-describedby"',
            script,
        )
        self.assertIn(
            'box.id = `${fieldId}-error`',
            script,
        )
        self.assertIn(
            'box.textContent = message',
            script,
        )

class ToastAccessibilityTest(unittest.TestCase):
    def test_toasts_have_accessible_roles_and_dismiss_controls(self):
        script = (
            TEMPLATES.parent / "static" / "JS" / "app.js"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'type === "error" ? "alert" : "status"',
            script,
        )
        self.assertIn(
            'setAttribute("aria-atomic", "true")',
            script,
        )
        self.assertIn(
            'setAttribute("aria-label", "Dismiss notification")',
            script,
        )
        self.assertIn(
            'dismiss.addEventListener("click"',
            script,
        )

    def test_toasts_pause_dismissal_while_hovered_or_focused(self):
        script = (
            TEMPLATES.parent / "static" / "JS" / "app.js"
        ).read_text(encoding="utf-8")

        self.assertIn('addEventListener("mouseenter", pause)', script)
        self.assertIn('addEventListener("mouseleave", resume)', script)
        self.assertIn('addEventListener("focusin", pause)', script)
        self.assertIn('addEventListener("focusout"', script)

    def test_toast_styles_support_keyboard_focus_and_reduced_motion(self):
        css = (
            TEMPLATES.parent / "static" / "CSS" / "style.css"
        ).read_text(encoding="utf-8")

        self.assertIn(".toast__dismiss:focus-visible", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)

class AjaxSubmissionSafetyTest(unittest.TestCase):
    def test_ajax_submission_checks_lock_before_sending_request(self):
        script = (
            TEMPLATES.parent / "static" / "JS" / "app.js"
        ).read_text(encoding="utf-8")

        lock_check = "if (this.isSubmitting) return;"
        lock_set = "this.isSubmitting = true;"
        request = "await Api.post(this.form.action, body)"

        self.assertIn(lock_check, script)
        self.assertIn(lock_set, script)
        self.assertLess(
            script.index(lock_check),
            script.index(request),
        )
        self.assertLess(
            script.index(lock_set),
            script.index(request),
        )

    def test_ajax_submission_lock_is_released_in_finally(self):
        script = (
            TEMPLATES.parent / "static" / "JS" / "app.js"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "finally {\n        this.isSubmitting = false;",
            script,
        )


class ApiResponseSafetyTest(unittest.TestCase):
    def setUp(self):
        self.script = (
            TEMPLATES.parent / "static" / "JS" / "app.js"
        ).read_text(encoding="utf-8")

    def test_invalid_json_is_replaced_with_safe_response(self):
        self.assertIn("data = await res.json();", self.script)
        self.assertIn("data = null;", self.script)
        self.assertIn(
            'message: "Unexpected server response."',
            self.script,
        )

    def test_non_object_json_responses_are_rejected(self):
        self.assertIn(
            'typeof data !== "object"',
            self.script,
        )
        self.assertIn("Array.isArray(data)", self.script)
        self.assertIn("!data ||", self.script)

    def test_ajax_forms_handle_http_errors_separately(self):
        self.assertIn(
            "const { status, data } = await Api.post",
            self.script,
        )
        self.assertIn(
            "status < 200 || status >= 300",
            self.script,
        )
        self.assertIn(
            "The server could not complete your request. Please try again.",
            self.script,
        )

    def test_expired_sessions_keep_existing_login_redirect(self):
        self.assertIn("if (res.status === 401)", self.script)
        self.assertIn('"/login?next="', self.script)
        self.assertIn("return { status: 401, data: { ok: false } };", self.script)

class DashboardTipReliabilityTest(unittest.TestCase):
    def setUp(self):
        self.script = (
            TEMPLATES.parent / "static" / "JS" / "dashboard.js"
        ).read_text(encoding="utf-8")

    def test_tip_toggle_prevents_duplicate_requests(self):
        self.assertIn("if (btn.disabled) return;", self.script)

    def test_tip_button_is_restored_in_finally(self):
        self.assertIn(
            "finally {\n        btn.disabled = false;",
            self.script,
        )

    def test_tip_toggle_handles_failed_responses(self):
        self.assertIn("Could not update that fix.", self.script)
        self.assertIn("Network problem. Please try again.", self.script)

class ListingSearchReliabilityTest(unittest.TestCase):
    def setUp(self):
        self.script = (
            TEMPLATES.parent / "static" / "JS" / "listings.js"
        ).read_text(encoding="utf-8")

    def test_new_search_cancels_previous_request(self):
        self.assertIn("this.controller.abort();", self.script)
        self.assertIn("new AbortController()", self.script)
        self.assertIn("signal: controller.signal", self.script)

    def test_stale_search_results_are_ignored(self):
        self.assertIn(
            "if (requestId !== this.requestId) return;",
            self.script,
        )

    def test_only_latest_search_clears_loading_state(self):
        self.assertIn(
            "if (requestId === this.requestId) {",
            self.script,
        )
        self.assertIn(
            'this.results.classList.remove("is-loading");',
            self.script,
        )

    def test_aborted_search_does_not_show_network_error(self):
        self.assertIn('err.name !== "AbortError"', self.script)

    def test_http_errors_are_handled(self):
        self.assertIn("if (!res.ok || !data.ok)", self.script)
