"""Automated Deal Fixes & Operational Tips.

Polymorphism: every tip is a subclass of DealTip and answers the same three questions
(applies? how much is it worth? what should the owner do?) in its own way.
TipEngine treats them all the same.
"""
from abc import ABC, abstractmethod

from app.models.utils.formatting import Money


class DealTip(ABC):
    """One improvement that would raise the business's sale value."""

    CODE = ""
    TITLE = ""
    TAG = "Valuation impact"

    def __init__(self, engine):
        self._engine = engine  # ValuationEngine

    # shortcuts used by subclasses
    @property
    def _latest(self):
        return self._engine.latest

    def _metric(self, code):
        return self._engine.metric(code)

    def _bench(self, code):
        b = self._engine.benchmark(code)
        return b.value if b else None

    def _misses(self, code):
        b, value = self._engine.benchmark(code), self._metric(code)
        return b is not None and value is not None and not b.is_beaten_by(value)

    # contract
    @abstractmethod
    def applies(self):
        """True when this fix is relevant for the business right now."""

    @abstractmethod
    def impact(self):
        """Estimated increase in valuation, in rupees."""

    @abstractmethod
    def description(self):
        """Plain-language advice, built from the business's own numbers."""

    def to_dict(self, applied=False):
        value = self.impact()
        return {"code": self.CODE, "title": self.TITLE, "tag": self.TAG,
                "description": self.description(), "impact": value,
                "impact_label": "+" + Money.short(value), "applied": applied}


class RecurringRevenueTip(DealTip):
    CODE, TITLE = "recurring_revenue", "Add Recurring Revenue Stream"

    def applies(self):
        return self._misses("recurring_revenue")

    def impact(self):
        return max(self._latest.ebitda, 0) * 0.5

    def description(self):
        return (f"Only {self._metric('recurring_revenue'):.0f}% of revenue repeats (industry "
                f"{self._bench('recurring_revenue'):.0f}%). Retainers or subscriptions lift your multiple.")


class EbitdaMarginTip(DealTip):
    CODE, TITLE = "ebitda_margin", "Improve EBITDA Margin"

    def applies(self):
        return self._misses("ebitda_margin")

    def impact(self):
        gap = (self._bench("ebitda_margin") - self._metric("ebitda_margin")) / 100
        return max(gap * self._latest.revenue * 0.5, 0) * self._engine.multiple()

    def description(self):
        return (f"Margin is {self._metric('ebitda_margin'):.1f}% vs {self._bench('ebitda_margin'):.0f}% "
                "industry. Closing half the gap through pricing and cost review adds real value.")


class GrossMarginTip(DealTip):
    CODE, TITLE = "gross_margin", "Raise Gross Margin"
    TAG = "Operations"

    def applies(self):
        return self._misses("gross_margin")

    def impact(self):
        gap = (self._bench("gross_margin") - self._metric("gross_margin")) / 100
        return max(gap * self._latest.revenue * 0.3, 0) * self._engine.multiple()

    def description(self):
        return (f"Gross margin is {self._metric('gross_margin'):.1f}% vs {self._bench('gross_margin'):.0f}%. "
                "Renegotiate supplier terms and trim low-margin products.")


class OwnerDependencyTip(DealTip):
    CODE, TITLE = "owner_hours", "Reduce Owner Dependency"
    TAG = "Operations"

    def applies(self):
        return self._misses("owner_hours")

    def impact(self):
        return max(self._latest.ebitda, 0) * 0.4

    def description(self):
        return (f"You work {self._metric('owner_hours'):.0f} hrs/week in the business. Document processes "
                "and promote a manager so buyers see it runs without you.")


class CustomerConcentrationTip(DealTip):
    CODE, TITLE = "customer_concentration", "Diversify Customer Base"

    def applies(self):
        return self._misses("customer_concentration")

    def impact(self):
        return max(self._latest.ebitda, 0) * 0.5

    def description(self):
        return (f"Your largest customer is {self._metric('customer_concentration'):.0f}% of revenue. "
                f"Buyers want it under {self._bench('customer_concentration'):.0f}%.")


class AcquisitionCostTip(DealTip):
    CODE, TITLE = "cac", "Optimize Customer Acquisition Cost"
    TAG = "Growth"

    def applies(self):
        return self._misses("cac")

    def impact(self):
        savings = (self._metric("cac") - self._bench("cac")) * self._latest.new_customers * 0.5
        return max(savings, 0) * self._engine.multiple()

    def description(self):
        return (f"Each new customer costs {Money.full(self._metric('cac'))} vs "
                f"{Money.full(self._bench('cac'))} industry. Shift spend to your best channels.")


class GrowthTip(DealTip):
    CODE, TITLE = "revenue_growth", "Accelerate Revenue Growth"
    TAG = "Growth"

    def applies(self):
        return self._misses("revenue_growth")

    def impact(self):
        return max(self._latest.ebitda, 0) * 0.4

    def description(self):
        return (f"Revenue grew {self._metric('revenue_growth'):.1f}% last year vs "
                f"{self._bench('revenue_growth'):.0f}% industry. A clear growth plan supports a higher price.")


class FinancialReportingTip(DealTip):
    CODE, TITLE = "financial_reporting", "Strengthen Financial Reporting"
    TAG = "Deal readiness"

    def applies(self):
        return True  # every seller benefits

    def impact(self):
        return self._engine.valuation() * 0.03

    def description(self):
        return "Monthly closes and a quality-of-earnings review cut buyer risk and speed up due diligence."


class TipEngine:
    """Runs every tip class, keeps the relevant ones and ranks them by rupee impact."""

    TIP_CLASSES = (RecurringRevenueTip, EbitdaMarginTip, GrossMarginTip, OwnerDependencyTip,
                   CustomerConcentrationTip, AcquisitionCostTip, GrowthTip, FinancialReportingTip)

    def __init__(self, engine, applied_codes=()):
        self.__engine = engine
        self.__applied = set(applied_codes)

    @classmethod
    def valid_code(cls, code):
        return any(t.CODE == code for t in cls.TIP_CLASSES)

    def tips(self, limit=6):
        if not self.__engine.has_data:
            return []
        relevant = [tip for tip in (cls(self.__engine) for cls in self.TIP_CLASSES) if tip.applies()]
        relevant.sort(key=lambda t: t.impact(), reverse=True)
        return [t.to_dict(applied=t.CODE in self.__applied) for t in relevant[:limit]]

    def potential_valuation(self, tips=None):
        tips = self.tips() if tips is None else tips
        return self.__engine.valuation() + sum(t["impact"] for t in tips if t["applied"])
