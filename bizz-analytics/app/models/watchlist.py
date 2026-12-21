
"""US-08: Buyer Watchlist Model."""

from app.database.db import execute, query_one, query_all, now_iso


class Watchlist:
    """Handles watchlist database operations."""

    STAGES = (
        "Interested",
        "Negotiation",
        "Due Diligence",
        "Agreement",
        "Completed",
        "Cancelled",
    )

    ALLOWED_FIELDS = {
        "business_name",
        "category",
        "estimated_value",
        "stage",
        "notes",
    }

    @staticmethod
    def get_all(user_id):
        return query_all(
            """SELECT * FROM watchlist_deals
               WHERE user_id = ? ORDER BY updated_at DESC, id DESC""",
            (user_id,),
        )

    @staticmethod
    def get_by_id(deal_id, user_id):
        return query_one(
            "SELECT * FROM watchlist_deals WHERE id = ? AND user_id = ?",
            (deal_id, user_id),
        )

    @classmethod
    def create(cls, user_id, data):
        timestamp = now_iso()

        cursor = execute(
            """INSERT INTO watchlist_deals
               (user_id, business_name, category, estimated_value,
                stage, notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                data["business_name"],
                data["category"],
                data["estimated_value"],
                data["stage"],
                data["notes"],
                timestamp,
                timestamp,
            ),
        )

        return cls.get_by_id(cursor.lastrowid, user_id)

    @classmethod
    def update(cls, deal_id, user_id, updates):
        updates = {
            key: value
            for key, value in updates.items()
            if key in cls.ALLOWED_FIELDS
        }

        updates["updated_at"] = now_iso()

        assignments = ", ".join(
            f"{field} = ?" for field in updates
        )

        values = list(updates.values()) + [deal_id, user_id]

        execute(
            f"""UPDATE watchlist_deals
                SET {assignments}
                WHERE id = ? AND user_id = ?""",
            values,
        )

        return cls.get_by_id(deal_id, user_id)

    @staticmethod
    def delete(deal_id, user_id):
        return execute(
            "DELETE FROM watchlist_deals WHERE id = ? AND user_id = ?",
            (deal_id, user_id),
        ).rowcount
