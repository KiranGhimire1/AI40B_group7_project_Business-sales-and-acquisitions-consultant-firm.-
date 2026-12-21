

"""Controller for consultant review reporting and moderation."""

import sqlite3

from app.database.db import query_one
from app.models.review_report import ReviewReport


def submit_review_report(review_id, reporter_id, reason, description=""):
    """Validate and submit a report against a review."""

    if not isinstance(reason, str) or not isinstance(description, str):
        return False, "Invalid report input."

    reason = reason.strip()
    description = description.strip()

    if reason not in ReviewReport.REASONS:
        return False, "Please select a valid report reason."

    if len(description) > 500:
        return False, "Description must be 500 characters or fewer."

    review = query_one(
        """
        SELECT id, buyer_id
        FROM consultant_reviews
        WHERE id = ?
        """,
        (review_id,),
    )

    if not review:
        return False, "Review not found."

    if review["buyer_id"] == reporter_id:
        return False, "You cannot report your own review."

    if ReviewReport.get_by_reporter(review_id, reporter_id):
        return False, "You have already reported this review."

    try:
        ReviewReport.create(
            review_id,
            reporter_id,
            reason,
            description,
        )
    except ValueError as exc:
        return False, str(exc)
    except sqlite3.IntegrityError:
        return False, "You have already reported this review."

    return True, "Review reported successfully."
