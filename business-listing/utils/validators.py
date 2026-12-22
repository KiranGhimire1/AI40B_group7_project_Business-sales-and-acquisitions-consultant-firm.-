import re
from datetime import date


class Validator:
    """Server-side input checks. Each method returns {field: message}; empty dict means valid."""

    EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    PHONE_PATTERN = re.compile(r"^[0-9+()\-\s]{7,20}$")
    ROLES = ("seller", "buyer", "consultant")
    MAX_AMOUNT = 999_999_999_999  # largest whole amount DECIMAL(14,2) can hold
    LISTING_STATUSES = ("draft", "active", "under_offer", "sold")

    # ---------- small private helpers ----------
    @staticmethod
    def _text(data, key):
        return str(data.get(key, "") or "").strip()

    @classmethod
    def _length(cls, errors, data, key, low, high, message):
        if not low <= len(cls._text(data, key)) <= high:
            errors[key] = message

    @staticmethod
    def _plain_number(value):
        """'Rs 42,60,000' -> '4260000'. An empty value gives ''."""
        text = "" if value is None else str(value)
        return text.replace(",", "").strip().removeprefix("Rs").strip()

    @classmethod
    def _number(cls, errors, data, key, low=0, high=MAX_AMOUNT, required=True, whole=False):
        raw = cls._plain_number(data.get(key))
        if raw == "":
            if required:
                errors[key] = "This field is required."
            return None
        try:
            value = int(raw) if whole else float(raw)
        except ValueError:
            errors[key] = "Enter a number." if not whole else "Enter a whole number."
            return None
        if not low <= value <= high:
            errors[key] = f"Must be between {low:,} and {high:,}."
            return None
        return value

    @classmethod
    def _password_errors(cls, password, field="password"):
        errors = {}
        if len(password) < 8:
            errors[field] = "Use at least 8 characters."
        elif len(password) > 128:
            errors[field] = "Use 128 characters or fewer."
        elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
            errors[field] = "Include at least one letter and one number."
        return errors

    # ---------- accounts ----------
    @classmethod
    def registration(cls, data):
        errors = {}
        cls._length(errors, data, "full_name", 2, 80, "Enter your full name (2-80 characters).")
        email = cls._text(data, "email")
        if not cls.EMAIL_PATTERN.match(email) or len(email) > 120:
            errors["email"] = "Enter a valid email address."
        if data.get("role") not in cls.ROLES:
            errors["role"] = "Choose how you will use Bizznalatics."
        errors.update(cls._password_errors(data.get("password", "")))
        if data.get("password", "") != data.get("confirm_password", ""):
            errors["confirm_password"] = "Passwords do not match."
        return errors

    @classmethod
    def profile(cls, data):
        errors = {}
        cls._length(errors, data, "full_name", 2, 80, "Enter your full name (2-80 characters).")
        phone = cls._text(data, "phone")
        if phone and not cls.PHONE_PATTERN.match(phone):
            errors["phone"] = "Use digits, spaces, + ( ) or - only (7-20 characters)."
        if data.get("role") not in cls.ROLES:
            errors["role"] = "Choose a role."
        for key in ("company", "job_title"):
            if len(cls._text(data, key)) > 100:
                errors[key] = "Keep it under 100 characters."
        if len(cls._text(data, "bio")) > 300:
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

    # ---------- listings ----------
    @classmethod
    def listing(cls, data, valid_category_ids):
        errors = {}
        cls._length(errors, data, "title", 3, 120, "Business name must be 3-120 characters.")
        cls._length(errors, data, "location", 2, 100, "Enter a location (2-100 characters).")
        cls._length(errors, data, "summary", 10, 300, "Write a short summary (10-300 characters).")
        if len(cls._text(data, "description")) > 5000:
            errors["description"] = "Keep the description under 5,000 characters."
        try:
            if int(data.get("category_id", 0)) not in valid_category_ids:
                errors["category_id"] = "Choose an industry."
        except (TypeError, ValueError):
            errors["category_id"] = "Choose an industry."
        cls._number(errors, data, "asking_price", 1)
        revenue = cls._number(errors, data, "annual_revenue")
        ebitda = cls._number(errors, data, "ebitda", -10 ** 11)
        if revenue is not None and ebitda is not None and ebitda > revenue:
            errors["ebitda"] = "EBITDA cannot be higher than revenue."
        elif revenue and ebitda is not None and ebitda < -999 * revenue:  # ebitda_margin is DECIMAL(7,2)
            errors["ebitda"] = "That loss is too large for the revenue entered."
        cls._number(errors, data, "employees", 0, 65535, whole=True)
        cls._number(errors, data, "year_established", 1800, date.today().year, whole=True)
        if data.get("status") not in cls.LISTING_STATUSES:
            errors["status"] = "Choose a status."
        return errors

    @classmethod
    def inquiry(cls, data):
        errors = {}
        cls._length(errors, data, "message", 10, 1000, "Write a message of 10-1000 characters.")
        return errors

    @classmethod
    def contact(cls, data):
        errors = {}
        cls._length(errors, data, "name", 2, 80, "Enter your name.")
        email = cls._text(data, "email")
        if not cls.EMAIL_PATTERN.match(email) or len(email) > 120:
            errors["email"] = "Enter a valid email address."
        cls._length(errors, data, "message", 10, 1000, "Write a message of 10-1000 characters.")
        return errors

    # ---------- my business ----------
    @classmethod
    def business(cls, data, valid_category_ids):
        errors = {}
        cls._length(errors, data, "name", 2, 120, "Business name must be 2-120 characters.")
        cls._length(errors, data, "location", 2, 100, "Enter a location.")
        try:
            if int(data.get("category_id", 0)) not in valid_category_ids:
                errors["category_id"] = "Choose an industry."
        except (TypeError, ValueError):
            errors["category_id"] = "Choose an industry."
        cls._number(errors, data, "founded_year", 1800, date.today().year, whole=True)
        return errors

    @classmethod
    def financials(cls, data):
        errors = {}
        cls._number(errors, data, "fiscal_year", 1990, date.today().year + 1, whole=True)
        revenue = cls._number(errors, data, "revenue", 1)
        ebitda = cls._number(errors, data, "ebitda", -10 ** 11)
        gross = cls._number(errors, data, "gross_profit", 0)
        if revenue is not None:
            if ebitda is not None and ebitda > revenue:
                errors["ebitda"] = "EBITDA cannot be higher than revenue."
            if gross is not None and gross > revenue:
                errors["gross_profit"] = "Gross profit cannot be higher than revenue."
        cls._number(errors, data, "recurring_revenue_pct", 0, 100)
        cls._number(errors, data, "top_customer_pct", 0, 100)
        cls._number(errors, data, "owner_hours_per_week", 0, 120, whole=True)
        cls._number(errors, data, "marketing_spend", 0)
        cls._number(errors, data, "new_customers", 0, 10 ** 7, whole=True)
        return errors

    @classmethod
    def revenue_stream(cls, data):
        errors = {}
        cls._length(errors, data, "label", 2, 60, "Name the stream (2-60 characters).")
        cls._number(errors, data, "amount", 1)
        return errors

    # ---------- converting clean input ----------
    @staticmethod
    def to_number(value, whole=False):
        raw = Validator._plain_number(value)
        if raw == "":
            return None
        return int(float(raw)) if whole else float(raw)
