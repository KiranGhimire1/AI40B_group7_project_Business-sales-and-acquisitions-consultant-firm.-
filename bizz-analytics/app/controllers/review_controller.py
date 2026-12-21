
"""Controller for consultant reviews."""

import sqlite3

from app.models.deal import Deal
from app.models.review import Review


def get_consultant_reviews(consultant_id, buyer_id=None):
    """Prepare reviews, rating summary, and buyer review status."""

    reviews = Review.get_by_consultant(consultant_id)
    summary = Review.get_summary(consultant_id)

    buyer_review = None

    if buyer_id is not None:
        buyer_review = Review.get_by_buyer(
            consultant_id,
            buyer_id,
        )

    return {
        "reviews": reviews,
        "review_summary": summary,
        "buyer_review": buyer_review,
    }


def submit_consultant_review(
    consultant_id,
    buyer_id,
    rating,
    comment,
):
    """Validate and submit a review from a genuine customer."""

    if not isinstance(rating, int) or isinstance(rating, bool):
        return False, "Please select a valid rating."

    if rating < 1 or rating > 5:
        return False, "Rating must be between 1 and 5."

    if not isinstance(comment, str) or not comment.strip():
        return False, "Please enter a review."

    comment = comment.strip()

    if len(comment) > 1000:
        return False, "Review must be 1000 characters or fewer."

    # Only buyers who completed a deal with this consultant can review.
    if not Deal.has_completed_consultant_deal(
        buyer_id,
        consultant_id,
    ):
        return False, (
            "You can review this consultant only after "
            "completing a deal with them."
        )

    if Review.get_by_buyer(consultant_id, buyer_id):
        return False, "You have already reviewed this consultant."

    try:
        Review.create(
            consultant_id,
            buyer_id,
            rating,
            comment,
        )
    except ValueError as exc:
        return False, str(exc)
    except sqlite3.IntegrityError:
        return False, "You have already reviewed this consultant."

    return True, "Your review was submitted successfully."
