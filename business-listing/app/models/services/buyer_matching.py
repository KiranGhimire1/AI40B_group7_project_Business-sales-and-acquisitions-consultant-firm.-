"""Scores how well a listing suits a buyer. The rules come from Kiran's buyer matching in sprint 5."""
from abc import ABC, abstractmethod

from app.models.utils.formatting import Money


class MatchRule(ABC):
    """One thing a buyer cares about. weight says how much it counts."""

    weight = 0

    @abstractmethod
    def applies(self, wish):
        """Did the buyer say anything about this?"""

    @abstractmethod
    def evaluate(self, wish, listing):
        """(points, "match" / "partial" / "miss", a sentence, what the sentence is about)"""


class IndustryRule(MatchRule):
    weight = 30

    def applies(self, wish):
        return bool(wish.categories)

    def evaluate(self, wish, listing):
        if listing.category_id in wish.categories:
            return self.weight, "match", "An industry you want", listing.category_name
        return 0, "miss", "Not one of your industries", listing.category_name


class BudgetRule(MatchRule):
    weight = 30
    TOLERANCE = 0.15  # up to 15% outside the budget still earns half the points

    def applies(self, wish):
        return wish.min_price is not None or wish.max_price is not None

    def evaluate(self, wish, listing):
        price = listing.asking_price
        low, high = float(wish.min_price or 0), float(wish.max_price or "inf")
        about = Money.short(price)
        if low <= price <= high:
            return self.weight, "match", "Within your budget", about
        if low * (1 - self.TOLERANCE) <= price <= high * (1 + self.TOLERANCE):
            return self.weight // 2, "partial", "Just outside your budget", about
        return 0, "miss", "Outside your budget", about


class PlaceRule(MatchRule):
    weight = 20

    def applies(self, wish):
        return bool(wish.places)

    def evaluate(self, wish, listing):
        place = listing.location.lower()
        if any(wanted.lower() in place for wanted in wish.places):
            return self.weight, "match", "In a place you want", listing.location
        return 0, "miss", "Not in your places", listing.location


class AtLeastRule(MatchRule):
    """Revenue or profit that has to reach a minimum."""

    weight = 10

    def __init__(self, wish_field, listing_field, enough, too_low):
        self.__wish_field, self.__listing_field = wish_field, listing_field
        self.__enough, self.__too_low = enough, too_low

    def applies(self, wish):
        return getattr(wish, self.__wish_field) is not None

    def evaluate(self, wish, listing):
        amount = getattr(listing, self.__listing_field)
        if amount >= getattr(wish, self.__wish_field):
            return self.weight, "match", self.__enough, Money.short(amount)
        return 0, "miss", self.__too_low, Money.short(amount)


class BuyerMatcher:
    """Score = points earned out of the points possible, as a percentage. Only what the buyer filled in counts."""

    GOOD = 40
    RULES = (IndustryRule(), BudgetRule(), PlaceRule(),
             AtLeastRule("min_revenue", "annual_revenue", "Revenue is high enough", "Revenue is below your minimum"),
             AtLeastRule("min_ebitda", "ebitda", "EBITDA is high enough", "EBITDA is below your minimum"))

    @classmethod
    def score(cls, wish, listing):
        """{"score": 0 to 100, "reasons": [...]}, or None when the buyer has not said anything."""
        earned = possible = 0
        reasons = []
        for rule in cls.RULES:
            if rule.applies(wish):
                points, status, text, about = rule.evaluate(wish, listing)
                earned, possible = earned + points, possible + rule.weight
                reasons.append({"status": status, "text": text, "about": about})
        return {"score": round(100 * earned / possible), "reasons": reasons} if possible else None

    @classmethod
    def __best(cls, pairs):
        """Pairs of (key, result) that are good enough, best first."""
        good = [(key, result) for key, result in pairs if result and result["score"] >= cls.GOOD]
        return sorted(good, key=lambda pair: -pair[1]["score"])

    @classmethod
    def listings_for(cls, wish, listings):
        return cls.__best((listing, cls.score(wish, listing)) for listing in listings)

    @classmethod
    def buyers_for(cls, listing, wishes):
        return cls.__best((wish, cls.score(wish, listing)) for wish in wishes)
