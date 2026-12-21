"""
============================================================
  OOP Concept: INHERITANCE (Buyer Preference Model)
============================================================
  - BuyerPreference INHERITS from BaseModel.
  - One row = what ONE buyer is looking for (industries,
    locations, budget, minimum revenue and profit).
  - Buyer Matching compares these rows with the businesses.
============================================================
"""

from decimal import Decimal

from app.models.base_model import BaseModel


class BuyerPreference(BaseModel):
    """What a buyer wants to buy."""

    @property
    def table(self):
        return "buyer_preferences"

    @staticmethod
    def __split(text):
        """'Retail, SaaS' -> ['Retail', 'SaaS']"""
        return [part.strip() for part in (text or "").split(",") if part.strip()]

    @staticmethod
    def __amount(value):
        return None if value is None else Decimal(value)

    def to_criteria(self, row):
        """Turn a database row into the simple dictionary the matching rules read."""
        return {
            "industries": self.__split(row["industries"]),
            "locations": self.__split(row["locations"]),
            "min_price": self.__amount(row["min_price"]),
            "max_price": self.__amount(row["max_price"]),
            "min_revenue": self.__amount(row["min_revenue"]),
            "min_profit": self.__amount(row["min_profit"]),
        }

    def load_for_user(self, user_id):
        """The saved preferences of a buyer, or None."""
        return self.find_by("user_id", user_id)

    def save_for_user(self, user_id, data):
        """INSERT the preferences, or UPDATE them if the buyer already has some."""
        self._execute(
            "INSERT INTO buyer_preferences (user_id, industries, locations, min_price, max_price, min_revenue, "
            "min_profit, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE industries = VALUES(industries), locations = VALUES(locations), "
            "min_price = VALUES(min_price), max_price = VALUES(max_price), min_revenue = VALUES(min_revenue), "
            "min_profit = VALUES(min_profit), updated_at = VALUES(updated_at)",
            (user_id, ",".join(data["industries"]), ",".join(data["locations"]), data["min_price"],
             data["max_price"], data["min_revenue"], data["min_profit"], self.now()),
        )

    def delete_for_user(self, user_id):
        self._execute("DELETE FROM buyer_preferences WHERE user_id = %s", (user_id,))

    def all_with_buyers(self):
        """Every buyer's preferences with the buyer's name and company (sellers see no email)."""
        return self._fetch_all(
            "SELECT p.*, u.name AS buyer_name, u.company AS buyer_company FROM buyer_preferences p "
            "JOIN users u ON u.id = p.user_id WHERE u.role = 'buyer' ORDER BY p.id"
        )
