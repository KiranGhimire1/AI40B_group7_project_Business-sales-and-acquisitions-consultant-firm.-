import re
from datetime import date, datetime, timedelta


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
    def new_password(cls, data):
        errors = cls._password_errors(data.get("password", ""))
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
    def buyer_preference(cls, data):
        errors = {}
        if len(cls._text(data, "locations")) > 200:
            errors["locations"] = "Keep it under 200 characters."
        low = cls._number(errors, data, "min_price", required=False)
        high = cls._number(errors, data, "max_price", required=False)
        if low is not None and high is not None and low > high:
            errors["max_price"] = "The highest price must be above the lowest."
        cls._number(errors, data, "min_revenue", required=False)
        cls._number(errors, data, "min_ebitda", required=False)
        return errors

    @classmethod
    def short_text(cls, data, key, high, message):
        errors = {}
        cls._length(errors, data, key, 1, high, message)
        return errors

    @classmethod
    def ticket(cls, data, categories):
        errors = {}
        cls._length(errors, data, "subject", 3, 120, "Write a subject (3-120 characters).")
        cls._length(errors, data, "body", 5, 2000, "Write your question (5-2,000 characters).")
        if data.get("category") not in categories:
            errors["category"] = "Choose what it is about."
        return errors

    @classmethod
    def consultant(cls, data, skills):
        errors = {}
        cls._length(errors, data, "headline", 5, 120, "Say what you do in 5 to 120 characters.")
        cls._length(errors, data, "about", 30, 1500, "Write 30 to 1,500 characters about yourself.")
        cls._length(errors, data, "location", 2, 80, "Write your city.")
        cls._length(errors, data, "languages", 0, 80, "Keep it under 80 characters.")
        cls._number(errors, data, "years", 0, 70, whole=True)
        cls._number(errors, data, "rate", 100, 1_000_000)
        if not skills:
            errors["skills"] = "Choose at least one skill."
        return errors

    @classmethod
    def review(cls, data):
        errors = {}
        if data.get("stars") not in ("1", "2", "3", "4", "5"):
            errors["stars"] = "Choose 1 to 5 stars."
        cls._length(errors, data, "body", 10, 1000, "Write 10 to 1,000 characters.")
        return errors

    @classmethod
    def meeting_time(cls, data, lengths, now):
        """(start, errors). start is None when it is wrong."""
        errors, start = {}, None
        try:
            start = datetime.fromisoformat(cls._text(data, "start")).replace(tzinfo=None, second=0, microsecond=0)
        except ValueError:
            errors["start"] = "Choose a date and a time."
        else:
            if start < now:
                errors["start"] = "Choose a time that is not in the past."
            elif start > now + timedelta(days=730):
                errors["start"] = "Choose a day in the next two years."
        if cls._text(data, "minutes") not in map(str, lengths):
            errors["minutes"] = "Choose how long it takes."
        return start, errors

    @classmethod
    def meeting(cls, data, lengths, reminders, now):
        start, errors = cls.meeting_time(data, lengths, now)
        cls._length(errors, data, "title", 2, 120, "Give the meeting a name (2-120 characters).")
        cls._length(errors, data, "place", 0, 200, "Keep it under 200 characters.")
        cls._length(errors, data, "notes", 0, 1000, "Keep it under 1,000 characters.")
        if cls._text(data, "remind") not in map(str, reminders):
            errors["remind"] = "Choose a reminder."
        return start, errors

    @classmethod
    def nda(cls, data, full_name):
        errors = {}
        if " ".join(cls._text(data, "signature").split()).casefold() != " ".join(full_name.split()).casefold():
            errors["signature"] = "Type your name exactly as it is in your profile."
        if data.get("agree") != "1":
            errors["agree"] = "Tick the box to accept the agreement."
        return errors

    @classmethod
    def offer(cls, data):
        errors = {}
        cls._number(errors, data, "offer", 1)
        if len(cls._text(data, "note")) > 500:
            errors["note"] = "Keep it under 500 characters."
        return errors

    @classmethod
    def reply(cls, data):
        errors = {}
        cls._length(errors, data, "body", 1, 1000, "Write a message of up to 1,000 characters.")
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

    # ---------- daily records ----------
    @classmethod
    def _day(cls, errors, data, key):
        """A date like 2026-12-23 that is not in the future."""
        try:
            day = date.fromisoformat(cls._text(data, key))
        except ValueError:
            errors[key] = "Choose a date."
            return
        if not date(2000, 1, 1) <= day <= date.today():
            errors[key] = "Choose a date that is not in the future."

    @classmethod
    def _choice(cls, errors, data, key, options):
        if cls._text(data, key) not in {str(option) for option in options}:
            errors[key] = "Choose one from the list."

    @classmethod
    def product(cls, data):
        errors = {}
        cls._length(errors, data, "name", 2, 80, "Name the product (2-80 characters).")
        cls._number(errors, data, "unit_price", 1, 10 ** 9)
        cls._number(errors, data, "unit_cost", 0, 10 ** 9)
        cls._number(errors, data, "stock", 0, 10 ** 7, whole=True)
        cls._number(errors, data, "lead_days", 0, 365, whole=True)
        return errors

    @classmethod
    def restock(cls, data, product_ids):
        errors = {}
        cls._choice(errors, data, "product_id", product_ids)
        cls._number(errors, data, "quantity", 1, 10 ** 6, whole=True)
        return errors

    @classmethod
    def sale(cls, data, product_ids, channels, payments):
        errors = cls.restock(data, product_ids)
        cls._choice(errors, data, "channel", channels)
        cls._choice(errors, data, "payment_method", payments)
        cls._day(errors, data, "sold_on")
        return errors

    @classmethod
    def ad_spend(cls, data, platforms):
        errors = {}
        cls._choice(errors, data, "platform", platforms)
        cls._day(errors, data, "spent_on")
        cls._number(errors, data, "amount", 1, 10 ** 9)
        cls._number(errors, data, "clicks", 0, 10 ** 8, whole=True)
        return errors

    @classmethod
    def email_campaign(cls, data):
        errors = {}
        cls._length(errors, data, "subject", 2, 120, "Write the subject (2-120 characters).")
        cls._day(errors, data, "sent_on")
        limit = cls._number(errors, data, "sent", 1, 10 ** 8, whole=True)
        for key, larger in (("delivered", "sent"), ("opened", "delivered"), ("clicked", "opened")):
            count = cls._number(errors, data, key, 0, 10 ** 8, whole=True)
            if count is not None and limit is not None and count > limit:
                errors[key] = f"This cannot be more than the number {larger}."
            limit = count
        return errors

    @classmethod
    def store_review(cls, data):
        errors = {}
        cls._choice(errors, data, "rating", range(1, 6))
        cls._day(errors, data, "reviewed_on")
        if len(cls._text(data, "comment")) > 300:
            errors["comment"] = "Keep it under 300 characters."
        return errors

    # ---------- converting clean input ----------
    @staticmethod
    def to_number(value, whole=False):
        raw = Validator._plain_number(value)
        if raw == "":
            return None
        return int(raw) if whole else float(raw)
