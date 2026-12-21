"""Input validation. Each function returns (clean_value, error_message_or_None)."""
import re

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")

INDUSTRIES = [
    "Retail", "Restaurant & Food", "Manufacturing", "Professional Services",
    "Healthcare", "Construction", "Real Estate", "Technology", "Hospitality",
    "Education", "Other",
]


def clean_name(v):
    v = (v or "").strip()
    if len(v) < 2:
        return v, "Full name must be at least 2 characters."
    if len(v) > 80:
        return v, "Full name must be 80 characters or fewer."
    return v, None


def clean_email(v):
    v = (v or "").strip().lower()
    if not v:
        return v, "Email is required."
    if len(v) > 254 or not EMAIL_RE.fullmatch(v):
        return v, "Enter a valid email address."
    if ".." in v or v.startswith(".") or v.endswith("."):
        return v, "Enter a valid email address."
    return v, None


def clean_phone(v):
    v = (v or "").strip()
    if v and (
        not PHONE_RE.fullmatch(v)
        or sum(char.isdigit() for char in v) < 7
    ):
        return v, "Enter a valid phone number (at least 7 digits)."
    return v, None


def clean_text(v, label, max_len):
    v = (v or "").strip()
    if len(v) > max_len:
        return v, f"{label} must be {max_len} characters or fewer."
    return v, None


def clean_industry(v):
    v = (v or "").strip()
    if v and v not in INDUSTRIES:
        return v, "Choose an industry from the list."
    return v, None


def password_error(pw):
    if len(pw or "") < 8:
        return "Password must be at least 8 characters."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "Password must include letters and numbers."
    return None
