"""Says which products to order more of, which to order less of, and how many."""
import math
from functools import lru_cache

from app.models.ai.download import FORECAST_FILE


class DemandForecaster:
    """Predicts sales for the coming weeks from past weeks.

    Recent weeks count more than old ones (each week back counts 15% less). The growth of the last
    8 weeks over the 8 before is then carried forward, limited so one odd month cannot run away.
    """

    NAME = "Predicted from the last 26 weeks of sales"
    WEEKS = 26

    KEEP = 0.85
    LOWEST, HIGHEST = 0.8, 1.25

    def per_day(self, weekly_units):
        """Expected units a day. weekly_units is oldest first."""
        if not weekly_units:
            return 0.0
        weekly_units = weekly_units[-self.WEEKS:]
        weights = [self.KEEP ** ago for ago in range(len(weekly_units) - 1, -1, -1)]
        level = sum(u * w for u, w in zip(weekly_units, weights)) / sum(weights)
        recent, before = sum(weekly_units[-8:]), sum(weekly_units[-16:-8])
        growth = recent / before if before else 1.0
        return level * min(max(growth, self.LOWEST), self.HIGHEST) ** 0.5 / 7

    def weeks_ahead(self, weekly, count):
        """The next weeks as {"low", "middle", "high"}. Simple maths gives one figure and no range."""
        week = self.per_day(weekly) * 7
        return [{"low": week, "middle": week, "high": week}] * count


class ChronosForecaster(DemandForecaster):
    """Predicts with the Hugging Face model. Uses the simple maths above for products with little history."""

    NAME = "Predicted by an AI model from Hugging Face (Chronos-Bolt), using up to 2 years of sales"
    FEWEST_WEEKS = 12
    WEEKS_AHEAD = 6    # about as far as an order has to last

    def __init__(self, model):
        self.__model = model
        self.__predict = lru_cache(maxsize=2000)(lambda weeks: model.predict(weeks)[:, :self.WEEKS_AHEAD].mean())

    def per_day(self, weekly_units):
        first_sale = next((i for i, units in enumerate(weekly_units) if units), len(weekly_units))
        weeks = tuple(weekly_units[first_sale:])  # weeks before the product existed say nothing
        if len(weeks) < self.FEWEST_WEEKS:
            return super().per_day(weekly_units)
        return max(float(self.__predict(weeks)), 0.0) / 7

    def weeks_ahead(self, weekly, count):
        if len(weekly) < self.FEWEST_WEEKS:
            return super().weeks_ahead(weekly, count)
        table = self.__model.predict(weekly)[:, :count].clip(min=0)  # rows go from cautious to hopeful
        return [{"low": float(week[0]), "middle": float(week.mean()), "high": float(week[-1])} for week in table.T]


@lru_cache(maxsize=1)
def best_forecaster():
    """The AI model when its file and numpy are on this computer, otherwise the simple maths."""
    try:
        from app.models.services.chronos_model import ChronosModel
        return ChronosForecaster(ChronosModel(FORECAST_FILE))
    except (ImportError, OSError):
        return DemandForecaster()


class StockAdvisor:
    """Compares the stock of each product with the sales it is likely to have."""

    COVER_DAYS = 30    # an order should last this long after it arrives
    SAFETY_DAYS = 7    # spare stock for a late delivery or a busy week
    TOO_MANY_DAYS = 90  # more stock than this ties up money

    def __init__(self, products, weekly_units, forecaster=None):
        self.__products = products
        self.__weekly_units = weekly_units
        self.__forecaster = forecaster or best_forecaster()

    @property
    def method(self):
        return self.__forecaster.NAME

    def __advise(self, product):
        a_day = self.__forecaster.per_day(self.__weekly_units.get(product.id, []))
        lasts = product.stock / a_day if a_day else None  # None: it is not selling
        advice = {"product": product, "per_day": a_day, "lasts_days": lasts and math.floor(lasts),
                  "action": "keep", "quantity": 0, "amount": 0.0}
        if a_day and lasts < product.lead_days + self.SAFETY_DAYS:
            wanted = a_day * (product.lead_days + self.COVER_DAYS + self.SAFETY_DAYS)
            quantity = math.ceil(wanted - product.stock)
            # Sales that would be lost over the next month without a new order
            missed = max(a_day * self.COVER_DAYS - product.stock, 0)
            advice.update(action="increase", quantity=quantity, order_cost=quantity * product.unit_cost,
                          amount=missed * product.unit_profit)
        elif product.stock and (lasts is None or lasts > self.TOO_MANY_DAYS):
            spare = math.floor(product.stock - a_day * (self.COVER_DAYS + self.SAFETY_DAYS))
            advice.update(action="reduce", quantity=spare, amount=spare * product.unit_cost)
        return advice

    def advice(self):
        """One entry per product. The ones that matter most in rupees come first."""
        return sorted((self.__advise(p) for p in self.__products), key=lambda a: -a["amount"])

    def only(self, action):
        return [a for a in self.advice() if a["action"] == action]
