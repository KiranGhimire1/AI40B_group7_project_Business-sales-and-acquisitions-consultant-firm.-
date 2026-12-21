
"""Profile controller: profile validation and business logic."""

import secrets
from datetime import datetime, timedelta

from flask import current_app

from app.database.db import utcnow
from app.models.user import User
from app.utils.validators import (
    clean_email,
    clean_industry,
    clean_name,
    clean_phone,
    clean_text,
)


class ProfileController:
    """Coordinates profile operations and validation."""

    @staticmethod
    def get_user(user_id):
        return User.get_by_id(user_id)

    @staticmethod
    def update_profile(user_id, data, current_user):
        errors = {}
        clean = {}

        for field, validator in (
            ("name", clean_name),
            ("phone", clean_phone),
            ("industry", clean_industry),
        ):
            clean[field], error = validator(data.get(field))
            if error:
                errors[field] = error

        clean["company"], error = clean_text(
            data.get("company"), "Company name", 100
        )
        if error:
            errors["company"] = error

        clean["location"], error = clean_text(
            data.get("location"), "Location", 100
        )
        if error:
            errors["location"] = error

        clean["bio"], error = clean_text(
            data.get("bio"), "About", 300
        )
        if error:
            errors["bio"] = error

        new_email, error = clean_email(
            data.get("email", current_user["email"])
        )

        if error:
            errors["email"] = error

        email_changed = (
            not error
            and new_email != current_user["email"].lower()
        )

        if (
            email_changed
            and User.email_in_use(new_email, current_user["id"])
        ):
            errors["email"] = (
                "That email address is already used by another account."
            )

        if errors:
            return {
                "success": False,
                "errors": errors,
            }

        User.update_profile(user_id, clean)

        message = "Profile updated successfully."
        dev_link = None

        if email_changed:
            dev_link = ProfileController.start_email_verification(
                user_id, new_email
            )
            message = (
                f"Profile updated. We sent a verification link to {new_email}. "
                "Your login email changes once you verify it."
            )

        elif (
            current_user["pending_email"]
            and new_email == current_user["email"].lower()
        ):
            User.cancel_pending_email(user_id)

        return {
            "success": True,
            "message": message,
            "dev_verify_link": dev_link,
        }

    @staticmethod
    def start_email_verification(user_id, new_email):
        token = secrets.token_urlsafe(32)

        expires = (
            utcnow()
            + timedelta(hours=current_app.config["EMAIL_TOKEN_HOURS"])
        )

        User.set_pending_email(
            user_id,
            new_email,
            token,
            expires.isoformat(),
        )

        return token if current_app.config["DEV_SHOW_VERIFY_LINK"] else None

    @staticmethod
    def verify_email(user_id, token):
        user = User.get_by_id(user_id)

        if not user:
            return False, "User account not found."

        pending_email = user["pending_email"]
        stored_token = user["pending_email_token"]
        expiry = user["pending_email_expires"]

        if not pending_email or not stored_token or not expiry:
            return False, (
                "This verification link is invalid or has expired. "
                "Request a new one from your profile."
            )

        if not secrets.compare_digest(stored_token, token):
            return False, (
                "This verification link is invalid or has expired. "
                "Request a new one from your profile."
            )

        try:
            expired = datetime.fromisoformat(expiry) <= utcnow()
        except (TypeError, ValueError):
            expired = True

        if expired:
            return False, (
                "This verification link is invalid or has expired. "
                "Request a new one from your profile."
            )

        if User.email_in_use(pending_email, user_id):
            return False, (
                "That email address is already used by another account."
            )

        User.verify_pending_email(user_id, pending_email)

        return True, "Email verified. Your account email has been updated."

    @staticmethod
    def resend_verification(user_id):
        user = User.get_by_id(user_id)

        if not user or not user["pending_email"]:
            return None

        return ProfileController.start_email_verification(
            user_id, user["pending_email"]
        )
