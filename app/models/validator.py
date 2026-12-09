import re
from abc import ABC, abstractmethod


class Validator(ABC):
    """Abstract rule for one form field. Every child answers check(value)
    with an error message, or None when the value is fine."""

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
