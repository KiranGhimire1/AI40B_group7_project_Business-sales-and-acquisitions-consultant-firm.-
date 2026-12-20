
"""Deal model for US-11: My Deals."""

from app.database.db import execute, insert, query_all, query_one, now_iso


class Deal:
    """Database operations for genuine buyer-seller transactions."""

    STATUSES = (
        "Proposed",
        "Negotiation",
        "Due Diligence",
        "Agreement",
        "Completed",
        "Declined",
        "Cancelled",
    )

    PROGRESS_STATUSES = (
        "Negotiation",
        "Due Diligence",
        "Agreement",
    )

    @staticmethod
    def get_by_id(deal_id):
        """Return a deal with participant names."""

        return query_one(
            """
            SELECT d.*,
                   b.name AS buyer_name,
                   s.name AS seller_name,
                   c.name AS consultant_name
            FROM deals d
            JOIN users b ON b.id = d.buyer_id
            JOIN users s ON s.id = d.seller_id
            LEFT JOIN users c ON c.id = d.consultant_id
            WHERE d.id = ?
            """,
            (deal_id,),
        )

    @staticmethod
    def get_for_user(user_id):
        """Return deals belonging to the buyer or seller."""

        return query_all(
            """
            SELECT d.*,
                   b.name AS buyer_name,
                   s.name AS seller_name,
                   c.name AS consultant_name
            FROM deals d
            JOIN users b ON b.id = d.buyer_id
            JOIN users s ON s.id = d.seller_id
            LEFT JOIN users c ON c.id = d.consultant_id
            WHERE d.buyer_id = ? OR d.seller_id = ?
            ORDER BY d.updated_at DESC
            """,
            (user_id, user_id),
        )

    @staticmethod
    def create(buyer_id, data):
        """Create a deal request from a buyer to a seller."""

        if not isinstance(data, dict):
            raise ValueError("Invalid deal information.")

        business_name = data.get("business_name")
        if not isinstance(business_name, str) or not business_name.strip():
            raise ValueError("Business name is required.")

        if len(business_name.strip()) > 150:
            raise ValueError("Business name cannot exceed 150 characters.")

        seller_id = data.get("seller_id")

        try:
            seller_id = int(seller_id)
            proposed_value = float(data.get("proposed_value"))
        except (TypeError, ValueError):
            raise ValueError("Seller and proposed value must be valid.")

        if proposed_value < 0:
            raise ValueError("Proposed value cannot be negative.")

        if proposed_value != proposed_value or proposed_value == float("inf"):
            raise ValueError("Proposed value must be finite.")

        buyer = query_one(
            "SELECT id FROM users WHERE id = ? AND role = 'buyer'",
            (buyer_id,),
        )

        seller = query_one(
            "SELECT id FROM users WHERE id = ? AND role = 'seller'",
            (seller_id,),
        )

        if not buyer:
            raise ValueError("Only buyers can create deal requests.")

        if not seller:
            raise ValueError("The selected seller does not exist.")

        if buyer_id == seller_id:
            raise ValueError("You cannot create a deal with yourself.")

        consultant_id = data.get("consultant_id")

        if consultant_id not in (None, ""):
            try:
                consultant_id = int(consultant_id)
            except (TypeError, ValueError):
                raise ValueError("Invalid consultant.")

            consultant = query_one(
                """
                SELECT id FROM users
                WHERE id = ? AND role = 'consultant'
                """,
                (consultant_id,),
            )

            if not consultant:
                raise ValueError("The selected consultant does not exist.")
        else:
            consultant_id = None

        currency = data.get("currency", "NPR")
        if currency not in ("NPR", "USD", "EUR", "GBP"):
            raise ValueError("Unsupported currency.")

        timestamp = now_iso()

        deal_id = insert(
            """
            INSERT INTO deals (
                buyer_id,
                seller_id,
                consultant_id,
                business_name,
                proposed_value,
                currency,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'Proposed', ?, ?)
            """,
            (
                buyer_id,
                seller_id,
                consultant_id,
                business_name.strip(),
                proposed_value,
                currency,
                timestamp,
                timestamp,
            ),
        )

        return Deal.get_by_id(deal_id)

    @staticmethod
    def respond(deal_id, seller_id, accept):
        """Allow only the assigned seller to accept or decline."""

        if not isinstance(accept, bool):
            raise ValueError("Invalid response.")

        deal = query_one(
            """
            SELECT * FROM deals
            WHERE id = ? AND seller_id = ?
            """,
            (deal_id, seller_id),
        )

        if not deal or deal["status"] != "Proposed":
            raise ValueError("This deal request is not available.")

        status = "Negotiation" if accept else "Declined"

        result = execute(
            """
            UPDATE deals
            SET status = ?, updated_at = ?
            WHERE id = ?
              AND seller_id = ?
              AND status = 'Proposed'
            """,
            (status, now_iso(), deal_id, seller_id),
        )

        if result.rowcount != 1:
            raise ValueError("The deal response could not be saved.")

        return Deal.get_by_id(deal_id)

    @staticmethod
    def update_progress(deal_id, user_id, new_status):
        """Allow either participant to advance deal progress."""

        if new_status not in Deal.PROGRESS_STATUSES:
            raise ValueError("Invalid deal progress.")

        deal = query_one(
            """
            SELECT * FROM deals
            WHERE id = ?
              AND (buyer_id = ? OR seller_id = ?)
            """,
            (deal_id, user_id, user_id),
        )

        if not deal or deal["status"] not in Deal.PROGRESS_STATUSES:
            raise ValueError("This deal cannot be updated.")

        current_index = Deal.PROGRESS_STATUSES.index(deal["status"])
        new_index = Deal.PROGRESS_STATUSES.index(new_status)

        if new_index < current_index:
            raise ValueError("Deal progress cannot move backwards.")

        if new_index == current_index:
            return Deal.get_by_id(deal_id)

        if new_index != current_index + 1:
            raise ValueError("Deal progress must advance one stage at a time.")

        result = execute(
            """
            UPDATE deals
            SET status = ?,
                buyer_confirmed = 0,
                seller_confirmed = 0,
                updated_at = ?
            WHERE id = ?
              AND (buyer_id = ? OR seller_id = ?)
              AND status = ?
            """,
            (
                new_status,
                now_iso(),
                deal_id,
                user_id,
                user_id,
                deal["status"],
            ),
        )

        if result.rowcount != 1:
            raise ValueError("Deal progress could not be updated.")

        return Deal.get_by_id(deal_id)

    @staticmethod
    def confirm_completion(deal_id, user_id):
        """Record separate completion confirmations from both parties."""

        deal = query_one(
            """
            SELECT * FROM deals
            WHERE id = ?
              AND (buyer_id = ? OR seller_id = ?)
            """,
            (deal_id, user_id, user_id),
        )

        if not deal or deal["status"] != "Agreement":
            raise ValueError("Only deals at Agreement can be completed.")

        if deal["buyer_id"] == user_id:
            if deal["buyer_confirmed"]:
                raise ValueError("You have already confirmed completion.")
            column = "buyer_confirmed"
        else:
            if deal["seller_confirmed"]:
                raise ValueError("You have already confirmed completion.")
            column = "seller_confirmed"

        timestamp = now_iso()

        result = execute(
            f"""
            UPDATE deals
            SET {column} = 1,
                status = CASE
                    WHEN
                        (buyer_confirmed = 1 OR ? = 'buyer')
                        AND
                        (seller_confirmed = 1 OR ? = 'seller')
                    THEN 'Completed'
                    ELSE status
                END,
                completed_at = CASE
                    WHEN
                        (buyer_confirmed = 1 OR ? = 'buyer')
                        AND
                        (seller_confirmed = 1 OR ? = 'seller')
                    THEN ?
                    ELSE completed_at
                END,
                updated_at = ?
            WHERE id = ?
              AND status = 'Agreement'
            """,
            (
                "buyer" if column == "buyer_confirmed" else "",
                "seller" if column == "seller_confirmed" else "",
                "buyer" if column == "buyer_confirmed" else "",
                "seller" if column == "seller_confirmed" else "",
                timestamp,
                timestamp,
                deal_id,
            ),
        )

        if result.rowcount != 1:
            raise ValueError("Completion confirmation could not be saved.")

        return Deal.get_by_id(deal_id)

    @staticmethod
    def cancel(deal_id, user_id):
        """Allow either participant to cancel an unfinished deal."""

        result = execute(
            """
            UPDATE deals
            SET status = 'Cancelled',
                updated_at = ?
            WHERE id = ?
              AND (buyer_id = ? OR seller_id = ?)
              AND status IN (
                  'Proposed',
                  'Negotiation',
                  'Due Diligence',
                  'Agreement'
              )
            """,
            (now_iso(), deal_id, user_id, user_id),
        )

        if result.rowcount != 1:
            raise ValueError("This deal cannot be cancelled.")

        return Deal.get_by_id(deal_id)

    @staticmethod
    def has_completed_consultant_deal(buyer_id, consultant_id):
        """Check whether a buyer completed a deal involving a consultant."""

        return query_one(
            """
            SELECT id
            FROM deals
            WHERE buyer_id = ?
              AND consultant_id = ?
              AND status = 'Completed'
              AND buyer_confirmed = 1
              AND seller_confirmed = 1
            LIMIT 1
            """,
            (buyer_id, consultant_id),
        ) is not None
    @staticmethod
    def get_available_sellers():
        """Return registered sellers for buyer deal requests."""

        return query_all(
            """
            SELECT id, name, company, location, industry
            FROM users
            WHERE role = 'seller'
            ORDER BY name COLLATE NOCASE
            """
        )