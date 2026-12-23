
"""Controller for buyer watchlist operations."""

import math

from app.models.watchlist import Watchlist


class WatchlistController:
    """Coordinates watchlist requests and business rules."""

    @staticmethod
    def _buyer_check(user):
        if user["role"] != "buyer":
            return "Buyer access only.", 403

        return None

    @staticmethod
    def get_all(user):
        denied = WatchlistController._buyer_check(user)

        if denied:
            return None, denied[0], denied[1]

        deals = Watchlist.get_all(user["id"])
        return {"deals": [dict(deal) for deal in deals]}, None, 200

    @staticmethod
    def create(user, data):
        denied = WatchlistController._buyer_check(user)

        if denied:
            return None, denied[0], denied[1]

        if not isinstance(data, dict):
            data = {}

        name = str(data.get("business_name", "")).strip()
        category = str(data.get("category", "")).strip()
        notes = str(data.get("notes", "")).strip()
        stage = data.get("stage", "Interested")

        try:
            value = float(data.get("estimated_value", 0))

            if not math.isfinite(value) or value < 0:
                raise ValueError

        except (TypeError, ValueError):
            return None, (
                "Estimated value must be a valid non-negative number.",
                400,
            ), 400

        if not name:
            return None, ("Business name is required.", 400), 400

        if stage not in Watchlist.STAGES:
            return None, ("Invalid deal stage.", 400), 400

        deal = Watchlist.create(
            user["id"],
            {
                "business_name": name,
                "category": category,
                "estimated_value": value,
                "stage": stage,
                "notes": notes,
            },
        )

        return {"deal": dict(deal)}, None, 201

    @staticmethod
    def update(user, deal_id, data):
        denied = WatchlistController._buyer_check(user)

        if denied:
            return None, denied[0], denied[1]

        user_id = user["id"]

        existing = Watchlist.get_by_id(deal_id, user_id)

        if not existing:
            return None, ("Deal not found.", 404), 404

        if not isinstance(data, dict):
            data = {}

        updates = {
            field: data[field]
            for field in Watchlist.ALLOWED_FIELDS
            if field in data
        }

        if "business_name" in updates:
            updates["business_name"] = str(
                updates["business_name"]
            ).strip()

            if not updates["business_name"]:
                return None, (
                    "Business name cannot be empty.",
                    400,
                ), 400

        if "stage" in updates:
            if updates["stage"] not in Watchlist.STAGES:
                return None, ("Invalid deal stage.", 400), 400

        if "estimated_value" in updates:
            try:
                value = float(updates["estimated_value"])

                if not math.isfinite(value) or value < 0:
                    raise ValueError

                updates["estimated_value"] = value

            except (TypeError, ValueError):
                return None, ("Invalid estimated value.", 400), 400

        if not updates:
            return None, ("No fields to update.", 400), 400

        updated = Watchlist.update(
            deal_id,
            user_id,
            updates,
        )

        return {"deal": dict(updated)}, None, 200

    @staticmethod
    def delete(user, deal_id):
        denied = WatchlistController._buyer_check(user)

        if denied:
            return None, denied[0], denied[1]

        deleted = Watchlist.delete(deal_id, user["id"])

        if not deleted:
            return None, ("Deal not found.", 404), 404

        return {"message": "Deal deleted."}, None, 200
