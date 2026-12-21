"""
============================================================
  OOP Concept: COMPOSITION (Buyer Matcher)
============================================================
  - BuyerMatcher is built from other objects it USES:
    a list of MatchRule objects, a BuyerPreference model
    and a Business model. (One object contains others.)
  - It matches in BOTH directions:
      buyer  -> the businesses that suit the buyer
      seller -> the buyers that suit the seller's businesses
  - Score = points earned / points possible, as a percentage.
    Only the things the buyer filled in count.
============================================================
"""

from app.models.buyer_preference import BuyerPreference
from app.models.business import Business
from app.models.match_rule import BudgetRule, IndustryRule, LocationRule, ProfitRule, RevenueRule


class BuyerMatcher:
    """Scores businesses against what buyers are looking for."""

    DEFAULT_MIN_SCORE = 40

    def __init__(self):
        """Create the rules and the models this matcher uses (Composition)."""
        self.rules = [IndustryRule(), BudgetRule(), LocationRule(), RevenueRule(), ProfitRule()]
        self.preferences = BuyerPreference()
        self.businesses = Business()

    @staticmethod
    def has_criteria(criteria):
        """Did the buyer fill in at least one thing?"""
        return any(criteria[key] not in (None, []) for key in criteria)

    def score(self, criteria, business):
        """Score ONE business: {"score": 0-100, "reasons": [...]}, or None when there is nothing to compare."""
        earned = possible = 0
        reasons = []
        for rule in self.rules:                     # every rule is called the same way (polymorphism)
            if not rule.applies(criteria):
                continue
            points, status, text = rule.evaluate(criteria, business)
            earned += points
            possible += rule.weight
            reasons.append({"label": rule.label, "status": status, "text": text})
        if possible == 0:
            return None
        return {"score": round(earned / possible * 100), "reasons": reasons}

    # ---------------------------------------------------------- buyer side
    def criteria_for_buyer(self, user_id):
        """The buyer's saved criteria, or None when nothing is saved yet."""
        row = self.preferences.load_for_user(user_id)
        if row is None:
            return None
        criteria = self.preferences.to_criteria(row)
        return criteria if self.has_criteria(criteria) else None

    def matches_for_buyer(self, user_id, min_score=DEFAULT_MIN_SCORE, limit=None):
        """The businesses that suit a buyer, best first. None when the buyer has no preferences yet."""
        criteria = self.criteria_for_buyer(user_id)
        if criteria is None:
            return None
        found = []
        for business in self.businesses.all_browsable():
            result = self.score(criteria, business)
            if result and result["score"] >= min_score:
                found.append({"business": business, **result})
        found.sort(key=lambda item: (-item["score"], -item["business"]["id"]))
        return found[:limit] if limit else found

    def score_for_buyer(self, user_id, business):
        """How well ONE business suits a buyer (business page), or None."""
        criteria = self.criteria_for_buyer(user_id)
        return None if criteria is None else self.score(criteria, business)

    # ---------------------------------------------------------- seller side
    def buyers_for_listing(self, business, min_score=DEFAULT_MIN_SCORE):
        """The buyers whose preferences suit one business, best first."""
        found = []
        for row in self.preferences.all_with_buyers():
            criteria = self.preferences.to_criteria(row)
            if not self.has_criteria(criteria):
                continue
            result = self.score(criteria, business)
            if result and result["score"] >= min_score:
                found.append({"name": row["buyer_name"], "company": row["buyer_company"],
                              "criteria": criteria, **result})
        found.sort(key=lambda item: (-item["score"], item["name"]))
        return found

    def buyers_for_seller(self, user_id, min_score=DEFAULT_MIN_SCORE):
        """For each of the seller's businesses: the buyers that suit it."""
        return [{"business": business, "buyers": self.buyers_for_listing(business, min_score)}
                for business in self.businesses.owned_by(user_id)]
