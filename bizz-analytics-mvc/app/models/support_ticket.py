
"""Support ticket model: database operations for customer support."""

import secrets

from app.database.db import execute, query_all, query_one, now_iso


class SupportTicket:
    """Creates and retrieves customer support tickets."""

    CATEGORIES = (
        "General",
        "Account",
        "Technical",
        "Valuation",
        "Watchlist",
        "Other",
    )

    @staticmethod
    def create(user_id, subject, category, message):
        reference = f"BA-{secrets.token_hex(4).upper()}"
        timestamp = now_iso()

        execute(
            """
            INSERT INTO support_tickets
                (reference, user_id, subject, category, message,
                 status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'Open', ?, ?)
            """,
            (
                reference, user_id, subject, category,
                message, timestamp, timestamp,
            ),
        )

        return SupportTicket.get_by_reference(reference, user_id)

    @staticmethod
    def get_by_reference(reference, user_id):
        return query_one(
            """
            SELECT * FROM support_tickets
            WHERE reference = ? AND user_id = ?
            """,
            (reference, user_id),
        )

    @staticmethod
    def get_all(user_id):
        return query_all(
            """
            SELECT * FROM support_tickets
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (user_id,),
        )
