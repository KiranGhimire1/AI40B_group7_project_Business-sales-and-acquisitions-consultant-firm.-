
"""Review model for consultant reviews."""

from app.database.db import (
    execute,
    insert,
    query_all,
    query_one,
    now_iso,
)


class Review:
    """Database operations for consultant reviews."""

    @staticmethod
    def get_by_consultant(consultant_id):
        """Return all reviews for a consultant."""

        return query_all(
            """
            SELECT
                r.id,
                r.consultant_id,
                r.buyer_id,
                r.rating,
                r.comment,
                r.created_at,
                r.updated_at,
                u.name AS buyer_name,
                u.avatar AS buyer_avatar
            FROM consultant_reviews r
            JOIN users u ON u.id = r.buyer_id
            WHERE r.consultant_id = ?
            ORDER BY r.created_at DESC, r.id DESC
            """,
            (consultant_id,),
        )

    @staticmethod
    def get_by_buyer(consultant_id, buyer_id):
        """Return a buyer's review for a particular consultant."""

        return query_one(
            """
            SELECT *
            FROM consultant_reviews
            WHERE consultant_id = ? AND buyer_id = ?
            """,
            (consultant_id, buyer_id),
        )

    @staticmethod
    def get_summary(consultant_id):
        """Return the average rating and total review count."""

        return query_one(
            """
            SELECT
                COUNT(*) AS total_reviews,
                ROUND(AVG(rating), 1) AS average_rating
            FROM consultant_reviews
            WHERE consultant_id = ?
            """,
            (consultant_id,),
        )

    @staticmethod
    def create(consultant_id, buyer_id, rating, comment):
        """Create a review after validating account roles."""

        consultant = query_one(
            "SELECT id FROM users WHERE id = ? AND role = 'consultant'",
            (consultant_id,),
        )

        buyer = query_one(
            "SELECT id FROM users WHERE id = ? AND role = 'buyer'",
            (buyer_id,),
        )

        if not consultant or not buyer:
            raise ValueError("Only buyers can review consultants.")

        timestamp = now_iso()

        return insert(
            """
            INSERT INTO consultant_reviews (
                consultant_id,
                buyer_id,
                rating,
                comment,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                consultant_id,
                buyer_id,
                rating,
                comment.strip(),
                timestamp,
                timestamp,
            ),
        )
