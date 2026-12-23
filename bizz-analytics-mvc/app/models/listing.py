from datetime import datetime, timedelta, timezone

from app.database.db import execute, insert, query_all, query_one, now_iso


class Listing:
    """Database operations for published business listings and activity."""

    VIEW_DEDUPLICATION_MINUTES = 30
    MAX_INQUIRY_LENGTH = 2000

    @staticmethod
    def get_public_by_id(listing_id):
        return query_one(
            """
            SELECT l.*, u.name AS seller_name, c.name AS consultant_name
            FROM listings l
            JOIN users u ON u.id = l.user_id
            LEFT JOIN users c ON c.id = l.consultant_id
            WHERE l.id = ?
              AND l.status = 'published'
              AND l.verification_status = 'approved'
            """,
            (listing_id,),
        )

    @staticmethod
    def get_public_listings():
        return query_all(
            """
            SELECT l.*, u.name AS seller_name, c.name AS consultant_name
            FROM listings l
            JOIN users u ON u.id = l.user_id
            LEFT JOIN users c ON c.id = l.consultant_id
            WHERE l.status = 'published'
              AND l.verification_status = 'approved'
            ORDER BY l.created_at DESC, l.id DESC
            """
        )

    @classmethod
    def record_view(cls, listing_id, viewer_id):
        """Record a listing view, excluding its owner and repeat views."""

        if (
            not isinstance(viewer_id, int)
            or isinstance(viewer_id, bool)
            or viewer_id < 1
        ):
            return False

        listing = query_one(
            """
            SELECT id, user_id
            FROM listings
            WHERE id = ?
              AND status = 'published'
              AND verification_status = 'approved'
            """,
            (listing_id,),
        )

        if listing is None or listing["user_id"] == viewer_id:
            return False

        cutoff = (
            datetime.now(timezone.utc)
            - timedelta(minutes=cls.VIEW_DEDUPLICATION_MINUTES)
        ).isoformat()

        recent_view = query_one(
            """
            SELECT id
            FROM listing_views
            WHERE listing_id = ?
              AND viewer_id = ?
              AND viewed_at >= ?
            LIMIT 1
            """,
            (listing_id, viewer_id, cutoff),
        )

        if recent_view:
            return False

        execute(
            """
            INSERT INTO listing_views (listing_id, viewer_id, viewed_at)
            VALUES (?, ?, ?)
            """,
            (listing_id, viewer_id, now_iso()),
        )

        return True

    @classmethod
    def create_inquiry(cls, listing_id, buyer_id, message):
        """Create a genuine inquiry from a registered buyer."""

        if not isinstance(message, str):
            raise ValueError("Inquiry message must be text.")

        message = message.strip()

        if not message:
            raise ValueError("Inquiry message is required.")

        if len(message) > cls.MAX_INQUIRY_LENGTH:
            raise ValueError(
                f"Inquiry message must be "
                f"{cls.MAX_INQUIRY_LENGTH} characters or fewer."
            )

        buyer = query_one(
            "SELECT id FROM users WHERE id = ? AND role = 'buyer'",
            (buyer_id,),
        )

        if not buyer:
            raise ValueError("Only registered buyers can submit inquiries.")

        listing = query_one(
            """
            SELECT id, user_id
            FROM listings
            WHERE id = ?
              AND status = 'published'
              AND verification_status = 'approved'
            """,
            (listing_id,),
        )

        if not listing:
            raise ValueError("This listing is not available.")

        if listing["user_id"] == buyer_id:
            raise ValueError("You cannot inquire about your own listing.")

        timestamp = now_iso()

        inquiry_id = insert(
            """
            INSERT INTO listing_inquiries
                (listing_id, buyer_id, message, status, created_at, updated_at)
            VALUES (?, ?, ?, 'New', ?, ?)
            """,
            (listing_id, buyer_id, message, timestamp, timestamp),
        )

        return query_one(
            """
            SELECT *
            FROM listing_inquiries
            WHERE id = ? AND buyer_id = ?
            """,
            (inquiry_id, buyer_id),
        )