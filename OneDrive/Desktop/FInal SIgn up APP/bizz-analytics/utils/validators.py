import re


class Validator:
    """Server-side input checks. Each method returns {field: message}; empty means valid."""

    EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    PHONE_PATTERN = re.compile(r"^[0-9+()\-\s]{7,20}$")

    @classmethod
    def _password_errors(cls, password, field="password"):
        errors = {}
        if len(password) < 8:
            errors[field] = "Use at least 8 characters."
        elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
            errors[field] = "Include at least one letter and one number."
        return errors

    @classmethod
    def registration(cls, data):
        errors = {}
        name = data.get("full_name", "").strip()
        email = data.get("email", "").strip()
        if not 2 <= len(name) <= 80:
            errors["full_name"] = "Enter your full name (2-80 characters)."
        if not cls.EMAIL_PATTERN.match(email) or len(email) > 120:
            errors["email"] = "Enter a valid email address."
        errors.update(cls._password_errors(data.get("password", "")))
        if data.get("password", "") != data.get("confirm_password", ""):
            errors["confirm_password"] = "Passwords do not match."
        return errors

    @classmethod
    def profile(cls, data):
        errors = {}
        name = data.get("full_name", "").strip()
        phone = data.get("phone", "").strip()
        if not 2 <= len(name) <= 80:
            errors["full_name"] = "Enter your full name (2-80 characters)."
        if phone and not cls.PHONE_PATTERN.match(phone):
            errors["phone"] = "Use digits, spaces, + ( ) or - only (7-20 characters)."
        if len(data.get("company", "").strip()) > 100:
            errors["company"] = "Keep it under 100 characters."
        if len(data.get("job_title", "").strip()) > 100:
            errors["job_title"] = "Keep it under 100 characters."
        if len(data.get("bio", "").strip()) > 300:
            errors["bio"] = "Keep your bio under 300 characters."
        return errors

    @classmethod
    def password_change(cls, data):
        errors = {}
        if not data.get("current_password", ""):
            errors["current_password"] = "Enter your current password."
        errors.update(cls._password_errors(data.get("new_password", ""), "new_password"))
        if data.get("new_password", "") != data.get("confirm_password", ""):
            errors["confirm_password"] = "Passwords do not match."
        return errors
