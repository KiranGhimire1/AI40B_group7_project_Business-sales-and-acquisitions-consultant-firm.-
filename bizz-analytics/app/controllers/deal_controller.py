"""Controller for US-11: My Deals."""

import math

from app.models.deal import Deal


class DealController:
    """Coordinates buyer-seller transaction operations."""

    @staticmethod
    def _participant_check(user):
        if user["role"] not in ("buyer", "seller"):
            return "Buyer or seller access only.", 403
        return None

    @staticmethod
    def get_all(user):
        denied = DealController._participant_check(user)
        if denied:
            return None, (denied[0], denied[1]), denied[1]

        deals = Deal.get_for_user(user["id"])
        return {"deals": [dict(deal) for deal in deals]}, None, 200

    @staticmethod
    def create(user, data):
        if user["role"] != "buyer":
            return None, ("Only buyers can create deal requests.", 403), 403

        if not isinstance(data, dict):
            data = {}

        try:
            raw_value = data.get("proposed_value")
            if isinstance(raw_value, bool):
                raise ValueError
            value = float(raw_value)
            if not math.isfinite(value) or value < 0:
                raise ValueError
        except (TypeError, ValueError):
            return None, ("Proposed value must be a valid non-negative number.", 400), 400

        payload = {
            "seller_id": data.get("seller_id"),
            "business_name": data.get("business_name"),
            "proposed_value": value,
            "currency": data.get("currency", "NPR"),
            "consultant_id": data.get("consultant_id"),
        }

        try:
            deal = Deal.create(user["id"], payload)
        except ValueError as exc:
            return None, (str(exc), 400), 400

        return {"deal": dict(deal)}, None, 201

    @staticmethod
    def respond(user, deal_id, data):
        if user["role"] != "seller":
            return None, ("Only sellers can respond to deal requests.", 403), 403

        if not isinstance(data, dict) or not isinstance(data.get("accept"), bool):
            return None, ("A valid accept response is required.", 400), 400

        try:
            deal = Deal.respond(deal_id, user["id"], data["accept"])
        except ValueError as exc:
            return None, (str(exc), 400), 400

        return {"deal": dict(deal)}, None, 200

    @staticmethod
    def update_progress(user, deal_id, data):
        denied = DealController._participant_check(user)
        if denied:
            return None, (denied[0], denied[1]), denied[1]

        if not isinstance(data, dict):
            data = {}

        try:
            deal = Deal.update_progress(
                deal_id, user["id"], data.get("status")
            )
        except ValueError as exc:
            return None, (str(exc), 400), 400

        return {"deal": dict(deal)}, None, 200

    @staticmethod
    def confirm_completion(user, deal_id):
        denied = DealController._participant_check(user)
        if denied:
            return None, (denied[0], denied[1]), denied[1]

        try:
            deal = Deal.confirm_completion(deal_id, user["id"])
        except ValueError as exc:
            return None, (str(exc), 400), 400

        return {"deal": dict(deal)}, None, 200

    @staticmethod
    def cancel(user, deal_id):
        denied = DealController._participant_check(user)
        if denied:
            return None, (denied[0], denied[1]), denied[1]

        try:
            deal = Deal.cancel(deal_id, user["id"])
        except ValueError as exc:
            return None, (str(exc), 400), 400

        return {"deal": dict(deal)}, None, 200
    @staticmethod
    def get_sellers(user):
        if user["role"] != "buyer":
            return None, ("Only buyers can view the seller directory.", 403), 403

        sellers = Deal.get_available_sellers()

        return {
            "sellers": [dict(seller) for seller in sellers]
        }, None, 200