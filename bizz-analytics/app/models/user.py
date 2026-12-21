
"""User model: database operations for user accounts and profiles."""

from app.database.db import execute, query_one, now_iso


class User:
    """Handles user profile and email database operations."""

    @staticmethod
    def get_by_id(user_id):
        """Retrieve a user by their ID."""
        return query_one(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        )

    @staticmethod
    def email_in_use(email, exclude_user_id=None):
        """Check whether another account already uses an email."""
        email = (email or "").strip().lower()

        if not email:
            return None

        if exclude_user_id is None:
            return query_one(
                "SELECT id FROM users WHERE email = ?",
                (email,),
            )

        return query_one(
            "SELECT id FROM users WHERE email = ? AND id <> ?",
            (email, exclude_user_id),
        )

    @staticmethod
    def update_profile(user_id, data):
        """Update the user's general profile information."""
        return execute(
            """UPDATE users
               SET name = ?, company = ?, phone = ?, location = ?,
                   industry = ?, bio = ?, updated_at = ?
               WHERE id = ?""",
            (
                data["name"],
                data["company"],
                data["phone"],
                data["location"],
                data["industry"],
                data["bio"],
                now_iso(),
                user_id,
            ),
        )

    @staticmethod
    def set_pending_email(user_id, email, token, expires):
        """Save a pending email change and its verification details."""
        return execute(
            """UPDATE users
               SET pending_email = ?, pending_email_token = ?,
                   pending_email_expires = ?
               WHERE id = ?""",
            (email, token, expires, user_id),
        )

    @staticmethod
    def cancel_pending_email(user_id):
        """Clear a pending email change."""
        return execute(
            """UPDATE users
               SET pending_email = NULL,
                   pending_email_token = NULL,
                   pending_email_expires = NULL
               WHERE id = ?""",
            (user_id,),
        )

    @staticmethod
    def verify_pending_email(user_id, email):
        """Apply a verified email change."""
        return execute(
            """UPDATE users
               SET email = ?, email_verified = 1,
                   pending_email = NULL,
                   pending_email_token = NULL,
                   pending_email_expires = NULL,
                   updated_at = ?
               WHERE id = ?""",
            (email, now_iso(), user_id),
        )

    @staticmethod
    def update_avatar(user_id, filename):
        """Save the user's avatar filename."""
        return execute(
            """UPDATE users
               SET avatar = ?, updated_at = ?
               WHERE id = ?""",
            (filename, now_iso(), user_id),
        )

    @staticmethod
    def remove_avatar(user_id):
        """Clear the user's avatar filename."""
        return execute(
            """UPDATE users
               SET avatar = '', updated_at = ?
               WHERE id = ?""",
            (now_iso(), user_id),
        )



    @staticmethod
    def update_preference(user_id, column, value):
        """Update one notification preference."""
        allowed_columns = {
            "notify_offers",
            "notify_deals",
            "notify_marketing",
        }

        if column not in allowed_columns:
            raise ValueError("Invalid preference column.")

        return execute(
            f"UPDATE users SET {column} = ?, updated_at = ? WHERE id = ?",
            (int(value), now_iso(), user_id),
        )
