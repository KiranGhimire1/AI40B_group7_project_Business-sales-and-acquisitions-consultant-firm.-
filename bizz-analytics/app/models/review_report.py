

"""Database model for consultant review reports."""

from app.database.db import (
    execute,
    insert,
    query_all,
    query_one,
    now_iso,
)


class ReviewReport:
    """Database operations for review reporting and moderation."""

    REASONS = (
        "Inappropriate content",
        "Fake or misleading review",
        "Harassment or abusive language",
        "Spam",
        "Other",
    )

    STATUSES = (
        "Pending",
        "Dismissed",
        "Action Taken",
    )

    @staticmethod
    def create(review_id, reporter_id, reason, description=""):
        """Submit a report against an existing review."""

        review = query_one(
            "SELECT id FROM consultant_reviews WHERE id = ?",
            (review_id,),
        )

        reporter = query_one(
            "SELECT id FROM users WHERE id = ?",
            (reporter_id,),
        )

        if not review:
            raise ValueError("Review not found.")

        if not reporter:
            raise ValueError("Reporter not found.")

        if reason not in ReviewReport.REASONS:
            raise ValueError("Please select a valid report reason.")

        description = (description or "").strip()
        timestamp = now_iso()

        return insert(
            """
            INSERT INTO review_reports (
                review_id,
                reporter_id,
                reason,
                description,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, 'Pending', ?, ?)
            """,
            (
                review_id,
                reporter_id,
                reason,
                description,
                timestamp,
                timestamp,
            ),
        )

    @staticmethod
    def get_by_reporter(review_id, reporter_id):
        """Check whether a user has already reported a review."""

        return query_one(
            """
            SELECT *
            FROM review_reports
            WHERE review_id = ? AND reporter_id = ?
            """,
            (review_id, reporter_id),
        )

    @staticmethod
    def get_all(status=None):
        """Return reports for the moderation interface."""

        if status:
            return query_all(
                """
                SELECT
                    rr.*,
                    cr.comment AS review_comment,
                    cr.rating,
                    cr.consultant_id,
                    reporter.name AS reporter_name,
                    buyer.name AS reviewer_name
                FROM review_reports rr
                JOIN consultant_reviews cr ON cr.id = rr.review_id
                JOIN users reporter ON reporter.id = rr.reporter_id
                JOIN users buyer ON buyer.id = cr.buyer_id
                WHERE rr.status = ?
                ORDER BY rr.created_at DESC
                """,
                (status,),
            )

        return query_all(
            """
            SELECT
                rr.*,
                cr.comment AS review_comment,
                cr.rating,
                cr.consultant_id,
                reporter.name AS reporter_name,
                buyer.name AS reviewer_name
            FROM review_reports rr
            JOIN consultant_reviews cr ON cr.id = rr.review_id
            JOIN users reporter ON reporter.id = rr.reporter_id
            JOIN users buyer ON buyer.id = cr.buyer_id
            ORDER BY rr.created_at DESC
            """
        )

    @staticmethod
    def update_status(report_id, status):
        """Update a report's moderation status."""

        if status not in ReviewReport.STATUSES:
            raise ValueError("Invalid moderation status.")

        return execute(
            """
            UPDATE review_reports
            SET status = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, now_iso(), report_id),
        ).rowcount
