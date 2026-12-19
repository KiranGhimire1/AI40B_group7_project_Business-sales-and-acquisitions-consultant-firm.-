"""
============================================================
  OOP Concept: ABSTRACTION & POLYMORPHISM (Matching Rules)
============================================================
  - MatchRule is an ABSTRACT class. It says every rule must
    answer two questions: applies() and evaluate().
  - IndustryRule, BudgetRule, LocationRule, RevenueRule and
    ProfitRule each OVERRIDE them in their own way.
  - BuyerMatcher calls every rule the same way (POLYMORPHISM).
  - evaluate() returns (points, status, text): status is
    "match", "partial" or "miss".
============================================================
"""

from abc import ABC, abstractmethod


def money(value):
    """Short money text for the reasons: 850000 -> $850k"""
    value = float(value)
    for limit, suffix in ((1_000_000, "M"), (1_000, "k")):
        if abs(value) >= limit:
            return "$" + f"{value / limit:.1f}".rstrip("0").rstrip(".") + suffix
    return f"${value:,.0f}"


class MatchRule(ABC):
    """One thing a buyer cares about. Subclasses set label and weight (how important it is)."""

    label = ""
    weight = 0

    @abstractmethod
    def applies(self, criteria):
        """Did the buyer say anything about this?"""
        pass

    @abstractmethod
    def evaluate(self, criteria, business):
        """Return (points, status, text) for one business."""
        pass


class IndustryRule(MatchRule):
    label = "Industry"
    weight = 30

    def applies(self, criteria):
        return bool(criteria["industries"])

    def evaluate(self, criteria, business):
        wanted = [name.lower() for name in criteria["industries"]]
        if business["industry"].lower() in wanted:
            return self.weight, "match", f"{business['industry']} is one of your industries"
        return 0, "miss", f"{business['industry']} is not in your industries"


class BudgetRule(MatchRule):
    label = "Budget"
    weight = 30
    TOLERANCE = 0.15   # up to 15% outside the budget still earns half the points

    def applies(self, criteria):
        return criteria["min_price"] is not None or criteria["max_price"] is not None

    def evaluate(self, criteria, business):
        price, low, high = float(business["asking_price"]), criteria["min_price"], criteria["max_price"]
        low = None if low is None else float(low)
        high = None if high is None else float(high)
        if (low is None or price >= low) and (high is None or price <= high):
            return self.weight, "match", f"Asking {money(price)} is within your budget"
        if (high is not None and price > high and price <= high * (1 + self.TOLERANCE)) or \
                (low is not None and price < low and price >= low * (1 - self.TOLERANCE)):
            return self.weight // 2, "partial", f"Asking {money(price)} is just outside your budget"
        return 0, "miss", f"Asking {money(price)} is outside your budget"


class LocationRule(MatchRule):
    label = "Location"
    weight = 20

    def applies(self, criteria):
        return bool(criteria["locations"])

    def evaluate(self, criteria, business):
        place = business["location"].lower()
        for wanted in criteria["locations"]:
            if wanted.lower() in place:
                return self.weight, "match", f"Located in {business['location']}"
        return 0, "miss", f"{business['location']} is not in your locations"


class RevenueRule(MatchRule):
    label = "Revenue"
    weight = 10

    def applies(self, criteria):
        return criteria["min_revenue"] is not None

    def evaluate(self, criteria, business):
        if business["revenue"] is None:
            return 0, "miss", "Revenue is not available yet"
        if business["revenue"] >= criteria["min_revenue"]:
            return self.weight, "match", f"Revenue {money(business['revenue'])} meets your minimum"
        return 0, "miss", f"Revenue {money(business['revenue'])} is below your minimum"


class ProfitRule(MatchRule):
    label = "Profit"
    weight = 10

    def applies(self, criteria):
        return criteria["min_profit"] is not None

    def evaluate(self, criteria, business):
        if business["profit"] is None:
            return 0, "miss", "Profit is not available yet"
        if business["profit"] >= criteria["min_profit"]:
            return self.weight, "match", f"Profit {money(business['profit'])} meets your minimum"
        return 0, "miss", f"Profit {money(business['profit'])} is below your minimum"
