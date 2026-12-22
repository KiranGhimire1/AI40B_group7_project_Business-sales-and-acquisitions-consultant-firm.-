"""
============================================================
  OOP Concept: ABSTRACTION & POLYMORPHISM (Validators)
============================================================
  - Validator is an ABSTRACT class with one method: check().
  - Every child class (NameValidator, EmailValidator, ...)
    OVERRIDES check() in its own way.
  - The controllers call check() on all of them in the same
    way, whatever the type: this is POLYMORPHISM.
  - check() returns an error message, or None when the value is fine.
============================================================
"""

import re
from abc import ABC, abstractmethod


class Validator(ABC):
    """Abstract rule for one form field."""

    @abstractmethod
    def check(self, value):
        pass


class NameValidator(Validator):
    def check(self, value):
        if len(value) < 2 or len(value) > 80:
            return "Name must be between 2 and 80 characters."
        return None


class EmailValidator(Validator):
    def check(self, value):
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$", value) or len(value) > 100:
            return "Enter a valid email address."
        return None


class PasswordValidator(Validator):
    def check(self, value):
        if len(value) < 8 or not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            return "Password must be at least 8 characters and contain a letter and a number."
        return None


class PhoneValidator(Validator):
    """Optional: an empty phone number is fine."""

    def check(self, value):
        if value and not re.match(r"^\+?[\d\s\-()]{7,20}$", value):
            return "Enter a valid phone number (digits, spaces, +, - or brackets)."
        return None


class TextValidator(Validator):
    """Optional text with a maximum length (company, location, about, notes)."""

    def __init__(self, label, max_length):
        self.label = label
        self.max_length = max_length

    def check(self, value):
        if len(value) > self.max_length:
            return f"{self.label} must be {self.max_length} characters or fewer."
        return None


class ChoiceValidator(Validator):
    """The value must be one of the allowed choices (an empty value is allowed when optional)."""

    def __init__(self, label, choices, required=False):
        self.label = label
        self.choices = tuple(choices)
        self.required = required

    def check(self, value):
        if not value:
            return f"Choose {self.label.lower()}." if self.required else None
        if value not in self.choices:
            return f"Choose {self.label.lower()} from the list."
        return None


class MoneyValidator(Validator):
    """Optional amount: a number that is zero or more."""

    def __init__(self, label):
        self.label = label

    def check(self, value):
        if not value:
            return None
        try:
            number = float(value.replace(",", ""))
        except ValueError:
            return f"{self.label} must be a number."
        if number < 0 or number != number or number > 1e12:
            return f"{self.label} must be zero or more."
        return None


class LengthValidator(Validator):
    """Required text with a minimum and a maximum length (for example a task title)."""

    def __init__(self, label, min_length, max_length):
        self.label = label
        self.min_length = min_length
        self.max_length = max_length

    def check(self, value):
        if len(value) < self.min_length or len(value) > self.max_length:
            return f"{self.label} must be between {self.min_length} and {self.max_length} characters."
        return None
