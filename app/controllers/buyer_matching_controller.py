"""
============================================================
  OOP Concept: INHERITANCE, COMPOSITION & POLYMORPHISM
                (Buyer Matching Controller)
============================================================
  - BuyerMatchingController INHERITS from BaseController.
  - It USES a BuyerMatcher (which USES the matching rules):
    Composition.
  - Buyers see the businesses that suit them. Sellers see the
    buyers that suit their businesses.
  - Private methods (__buyer_page, __seller_page) belong to
    this class only: Encapsulation.
============================================================
"""

from flask import flash, render_template, request

from app.controllers.base_controller import BaseController
from app.models.business import Business
from app.models.buyer_matcher import BuyerMatcher
from app.models.buyer_preference import BuyerPreference
from app.models.validator import ChoiceValidator, MoneyValidator, TextValidator


class BuyerMatchingController(BaseController):
    """Buyer Matching: preferences, ranked matches and the buyers interested in a seller's businesses."""

    MIN_SCORES = (0, 40, 60, 80)         # the "show matches of at least ..." choices

    def __init__(self):
        super().__init__()
        self.matcher = BuyerMatcher()
        self.preference_model = BuyerPreference()

    def matches(self):
        """GET /matching : buyers see their matches, sellers see interested buyers."""
        denied = self.login_required()
        if denied:
            return denied
        minimum = request.args.get("min", BuyerMatcher.DEFAULT_MIN_SCORE, type=int)
        if minimum not in self.MIN_SCORES:
            minimum = BuyerMatcher.DEFAULT_MIN_SCORE
        role = self.get_current_role()
        if role == "buyer":
            return self.__buyer_page(minimum)
        if role == "seller":
            return self.__seller_page(minimum)
        return render_template("matching.html", mode="other")

    def save_preferences(self):
        """POST /matching/preferences"""
        denied = self.login_required() or self.csrf_check("matching.matches") or self.role_required("buyer")
        if denied:
            return denied
        industries = [name.strip() for name in request.form.getlist("industries")]
        locations_text, min_price, max_price, min_revenue, min_profit = self.get_form_data(
            "locations", "min_price", "max_price", "min_revenue", "min_profit")
        form = {"industries": industries, "locations": locations_text, "min_price": min_price,
                "max_price": max_price, "min_revenue": min_revenue, "min_profit": min_profit}

        errors = {}
        for name in industries:                                    # same call for every rule: check()
            error = ChoiceValidator("an industry", Business.INDUSTRIES).check(name)
            if error:
                errors["industries"] = error
        for field, rule in (("locations", TextValidator("Locations", 255)), ("min_price", MoneyValidator("Minimum budget")),
                            ("max_price", MoneyValidator("Maximum budget")), ("min_revenue", MoneyValidator("Minimum revenue")),
                            ("min_profit", MoneyValidator("Minimum profit"))):
            error = rule.check(form[field])
            if error:
                errors[field] = error
        low, high = self.to_decimal(min_price), self.to_decimal(max_price)
        if "min_price" not in errors and "max_price" not in errors and low is not None and high is not None and low > high:
            errors["max_price"] = "Maximum budget must be at least the minimum budget."
        if errors:
            flash("Please fix the highlighted fields.", "error")
            return self.__buyer_page(BuyerMatcher.DEFAULT_MIN_SCORE, errors=errors, form=form, status=422)

        locations = [part.strip() for part in locations_text.split(",") if part.strip()][:10]
        self.preference_model.save_for_user(self.get_current_user_id(), {
            "industries": industries, "locations": locations, "min_price": low, "max_price": high,
            "min_revenue": self.to_decimal(min_revenue), "min_profit": self.to_decimal(min_profit)})
        return self.flash_and_redirect("Preferences saved. Your matches are updated.", "success", "matching.matches")

    def clear_preferences(self):
        """POST /matching/preferences/clear"""
        denied = self.login_required() or self.csrf_check("matching.matches") or self.role_required("buyer")
        if denied:
            return denied
        self.preference_model.delete_for_user(self.get_current_user_id())
        return self.flash_and_redirect("Preferences cleared.", "info", "matching.matches")

    # — Private helpers ————————————————————————————————

    def __summary(self, criteria):
        """The buyer's preferences as short readable text."""
        parts = []
        if criteria["industries"]:
            parts.append(("Industries", ", ".join(criteria["industries"])))
        if criteria["locations"]:
            parts.append(("Locations", ", ".join(criteria["locations"])))
        if criteria["min_price"] is not None or criteria["max_price"] is not None:
            low = self.money_short(criteria["min_price"]) if criteria["min_price"] is not None else "any"
            high = self.money_short(criteria["max_price"]) if criteria["max_price"] is not None else "any"
            parts.append(("Budget", f"{low} to {high}"))
        if criteria["min_revenue"] is not None:
            parts.append(("Min revenue", self.money_short(criteria["min_revenue"])))
        if criteria["min_profit"] is not None:
            parts.append(("Min profit", self.money_short(criteria["min_profit"])))
        return parts

    def __buyer_page(self, minimum, errors=None, form=None, status=200):
        user_id = self.get_current_user_id()
        saved = self.preference_model.load_for_user(user_id)
        if form is None:
            criteria = self.preference_model.to_criteria(saved) if saved else None
            form = {"industries": criteria["industries"] if criteria else [],
                    "locations": ", ".join(criteria["locations"]) if criteria else "",
                    "min_price": self.__plain(criteria and criteria["min_price"]),
                    "max_price": self.__plain(criteria and criteria["max_price"]),
                    "min_revenue": self.__plain(criteria and criteria["min_revenue"]),
                    "min_profit": self.__plain(criteria and criteria["min_profit"])}
        found = self.matcher.matches_for_buyer(user_id, minimum)
        results = None
        if found is not None:
            results = [{"business": self.present_business(m["business"]), "score": m["score"], "reasons": m["reasons"]}
                       for m in found]
        criteria = self.matcher.criteria_for_buyer(user_id)
        return render_template("matching.html", mode="buyer", form=form, errors=errors or {}, results=results,
                               summary=self.__summary(criteria) if criteria else [], minimum=minimum,
                               min_scores=self.MIN_SCORES, industries=Business.INDUSTRIES), status

    def __seller_page(self, minimum):
        groups = []
        for group in self.matcher.buyers_for_seller(self.get_current_user_id(), minimum):
            groups.append({
                "business": self.present_business(group["business"]),
                "buyers": [{"name": b["name"], "company": b["company"], "score": b["score"], "reasons": b["reasons"],
                            "wants": self.__summary(b["criteria"])} for b in group["buyers"]],
            })
        return render_template("matching.html", mode="seller", groups=groups, minimum=minimum, min_scores=self.MIN_SCORES)

    @staticmethod
    def __plain(value):
        """Decimal('300000.00') -> '300000' for an input box."""
        if value is None:
            return ""
        return str(int(value)) if value == int(value) else str(value)
