"""Adds up a business's sales, adverts, emails and reviews for a number of days."""
from calendar import monthrange
from datetime import date, timedelta
from functools import cached_property

from app.models import AdSpend, EmailCampaign, Product, Sale, StoreReview
from app.models.utils.formatting import Money


def percent(part, whole):
    return round(part / whole * 100, 1) if whole else 0.0


class SalesReport:
    """Figures for `days` days, compared with the same number of days before.

    The period ends on the last day that has a sale. An owner who has not entered this
    week's sales yet still sees a full period, and the pages always show the dates.
    Each figure is only read from the database the first time something asks for it.
    """

    def __init__(self, business_id, days=30, last_day=None, name=None):
        self.__business_id = business_id
        self.__days = days
        self.__last_day = last_day or Sale.last_day(business_id)
        self.__name = name

    GOOD_ROAS = 5  # a full circle on the ROAS dial

    # ---------- period ----------
    days = property(lambda self: self.__days)
    end = property(lambda self: self.__last_day)

    @property
    def has_data(self):
        return self.__last_day is not None

    @property
    def start(self):
        return self.end - timedelta(days=self.__days - 1)

    @property
    def period_name(self):
        return self.__name or {1: "On the last day with sales", 7: "In the last 7 days",
                365: "In the last 12 months"}.get(self.__days, f"In the last {self.__days} days")

    @property
    def is_month(self):
        return self.__name is not None

    @property
    def dates(self):
        def text(day):
            return f"{day.day} {day:%b %Y}"
        return text(self.end) if self.__days == 1 else f"{text(self.start)} to {text(self.end)}"

    def for_days(self, days):
        """The same business over another period."""
        return SalesReport(self.__business_id, days, self.__last_day)

    def for_month(self, month, year=None):
        """One calendar month. Without a year it is the latest one that has started."""
        year = year or self.end.year - (month > self.end.month)
        last = min(date(year, month, monthrange(year, month)[1]), max(self.end, date(year, month, 1)))
        return SalesReport(self.__business_id, last.day, last, f"In {last:%B %Y}")

    # ---------- sales ----------
    @cached_property
    def products(self):
        return Product.for_business(self.__business_id)

    @cached_property
    def __rows(self):
        return Sale.grouped(self.__business_id, self.start, self.end)

    @cached_property
    def __rows_before(self):
        shift = timedelta(days=self.__days)
        return Sale.grouped(self.__business_id, self.start - shift, self.end - shift)

    @staticmethod
    def __add_up(rows, channels=None, payment=None, product_ids=None):
        chosen = [r for r in rows if (channels is None or r["channel"] in channels)
                  and (payment is None or r["payment_method"] == payment)
                  and (product_ids is None or r["product_id"] in product_ids)]
        return {key: sum(r[key] for r in chosen) for key in ("revenue", "profit", "units")}

    def total(self, **only):
        """Revenue, profit and units. Narrow it with channels=, payment= or product_ids=."""
        return self.__add_up(self.__rows, **only)

    def total_before(self, **only):
        return self.__add_up(self.__rows_before, **only)

    def change(self, key, **only):
        """Growth against the period before in percent, or None when there was nothing before."""
        before = self.total_before(**only)[key]
        return percent(self.total(**only)[key] - before, before) if before > 0 else None

    def __split(self, names, field):
        whole = self.total()["revenue"]
        parts = [{"key": key, "name": name, **self.total(**{field: key if field == "payment" else (key,)})}
                 for key, name in names.items()]
        for part in parts:
            part["share"] = percent(part["revenue"], whole)
        return sorted((p for p in parts if p["units"]), key=lambda p: -p["revenue"])

    @cached_property
    def payments(self):
        return self.__split(Sale.PAYMENTS, "payment")

    @cached_property
    def channels(self):
        return self.__split(Sale.CHANNELS, "channels")

    @cached_property
    def product_sales(self):
        """Every product with its sales, the one that sells most units first."""
        rows = []
        for product in self.products:
            rows.append({"product": product, **self.total(product_ids=(product.id,)),
                         "change": self.change("units", product_ids=(product.id,))})
        return sorted(rows, key=lambda r: -r["units"])

    @cached_property
    def movers(self):
        """What changed the profit against the period before: (name, rupees), the biggest gain first."""
        moves = []
        for product in self.products:
            only = {"product_ids": (product.id,)}
            moves.append((product.name, self.total(**only)["profit"] - self.total_before(**only)["profit"]))
        moves.append(("Advert spending", self.__ad_spend_before - self.ads["spend"]))
        return sorted((m for m in moves if m[1]), key=lambda m: -m[1])

    def weekly_revenue(self, only=None, weeks=104):
        """Revenue in each of the last weeks, oldest first, starting from the first week with a sale."""
        first = self.end - timedelta(days=weeks * 7 - 1)
        totals = [0.0] * weeks
        for row in Sale.daily(self.__business_id, first, self.end, **(only or {})):
            totals[(row["sold_on"] - first).days // 7] += row["revenue"]
        started = next((i for i, value in enumerate(totals) if value), weeks - 1)
        return totals[started:]

    @cached_property
    def timeline(self):
        return self.timeline_of({})

    def timeline_of(self, only):
        """Revenue and profit over the period in 12 to 30 equal steps, for the line chart.
        `only` narrows it to a channel, payment method or product, like total()."""
        size = 1 if self.__days <= 31 else 7 if self.__days <= 120 else 30
        steps = self.__days // size
        first = self.end - timedelta(days=steps * size - 1)
        points = [{"from": (first + timedelta(days=i * size)).isoformat(),
                   "to": (first + timedelta(days=(i + 1) * size - 1)).isoformat(), "revenue": 0.0, "profit": 0.0}
                  for i in range(steps)]
        for row in Sale.daily(self.__business_id, first, self.end, **only):
            point = points[(row["sold_on"] - first).days // size]
            point["revenue"] += row["revenue"]
            point["profit"] += row["profit"]
        return points

    @cached_property
    def best_revenue(self):
        """The most revenue this many days in a row made during the past year."""
        first = self.end - timedelta(days=364)
        by_day = [0.0] * 365
        for row in Sale.daily(self.__business_id, first, self.end):
            by_day[(row["sold_on"] - first).days] = row["revenue"]
        size = min(self.__days, 365)
        return max(sum(by_day[i:i + size]) for i in range(365 - size + 1))

    # ---------- adverts ----------
    @cached_property
    def __ad_weeks(self):
        profit = Sale.weekly_ad_profit(self.__business_id, self.start, self.end)
        return [{**week, "profit": profit.get((week["platform"], week["weeks_ago"]), 0.0)}
                for week in AdSpend.weekly(self.__business_id, self.start, self.end)]

    def __ad_figures(self, platforms):
        weeks = [w for w in self.__ad_weeks if w["platform"] in platforms]
        sales = self.total(channels=platforms)
        spend = sum(w["spend"] for w in weeks)
        won = sum(w["profit"] > w["spend"] for w in weeks)
        return {"spend": spend, "clicks": sum(w["clicks"] for w in weeks), "revenue": sales["revenue"],
                "profit": sales["profit"] - spend, "roas": round(sales["revenue"] / spend, 1) if spend else 0.0,
                "weeks": len(weeks), "weeks_won": won, "success": percent(won, len(weeks))}

    @cached_property
    def ads(self):
        """All adverts together. A week is a success when the profit on its sales was more than its cost."""
        return self.__ad_figures(Sale.AD_CHANNELS)

    @cached_property
    def ad_platforms(self):
        rows = [{"key": key, "name": Sale.CHANNELS[key], **self.__ad_figures((key,))} for key in Sale.AD_CHANNELS]
        return sorted((r for r in rows if r["spend"]), key=lambda r: -r["roas"])

    def product_profits(self, channels=None):
        """What each product earned after its goods and its share of the adverts, the biggest loss first.
        channels: only the sales from these. Advert spending is recorded for a platform, not for a product, so a
        product carries the part of a platform's cost that matches its part of the sales there: an estimate.
        A platform that sold nothing is shared out by all the sales counted here."""
        rows = []
        platforms = [p for p in self.ad_platforms if channels is None or p["key"] in channels]
        everything = self.total(channels=channels)["revenue"]
        for product in self.products:
            sales = self.total(product_ids=(product.id,), channels=channels)
            if sales["units"]:
                adverts = sum(p["spend"] * self.total(product_ids=(product.id,), channels=(p["key"],))["revenue"] / p["revenue"]
                              if p["revenue"] else p["spend"] * sales["revenue"] / everything for p in platforms)
                rows.append({"product": product, **sales, "adverts": adverts, "profit": sales["profit"] - adverts})
        return sorted(rows, key=lambda r: r["profit"])

    # ---------- profit ----------
    @cached_property
    def __ad_spend_before(self):
        shift = timedelta(days=self.__days)
        return sum(w["spend"] for w in AdSpend.weekly(self.__business_id, self.start - shift, self.end - shift))

    @property
    def profit(self):
        """What is left of the sales after paying for the goods and the adverts."""
        return self.total()["profit"] - self.ads["spend"]

    @property
    def cost_of_goods(self):
        total = self.total()
        return total["revenue"] - total["profit"]

    @cached_property
    def profit_change(self):
        """Growth of the profit in percent, or None when the period before made none."""
        before = self.total_before()["profit"] - self.__ad_spend_before
        return percent(self.profit - before, before) if before > 0 else None

    # ---------- emails and reviews ----------
    @cached_property
    def emails(self):
        counts = EmailCampaign.totals(self.__business_id, self.start, self.end)
        return {**counts, "delivery_rate": percent(counts["delivered"], counts["sent"]),
                "open_rate": percent(counts["opened"], counts["delivered"]),
                "click_rate": percent(counts["clicked"], counts["delivered"])}

    @cached_property
    def reviews(self):
        found = StoreReview.between(self.__business_id, self.start, self.end)
        ratings = [r.rating for r in found]
        return {"count": len(found), "average": round(sum(ratings) / len(ratings), 1) if ratings else 0.0,
                "latest": found[:3], "stars": [(n, ratings.count(n)) for n in range(5, 0, -1)]}

    # ---------- summary for the Home page ----------
    def dials(self):
        """The round charts on Home. `fill` is how much of the circle is coloured, from 0 to 100."""
        whole = self.total()["revenue"]

        def share(channels):
            revenue = self.total(channels=channels)["revenue"]
            part = percent(revenue, whole)
            return {"value": Money.short(revenue), "fill": part, "note": f"{part:.0f}% of all sales"}

        ads, emails, reviews = self.ads, self.emails, self.reviews
        of_best = percent(whole, self.best_revenue)
        return [
            {"label": "Total revenue", "value": Money.short(whole), "fill": of_best,
             "note": f"{of_best:.0f}% of your best {self.__days} days"},
            {"label": "Email revenue", **share(("email",))},
            {"label": "Ad revenue", **share(Sale.AD_CHANNELS)},
            {"label": "Website revenue", **share(("website",))},
            {"label": "Email delivery rate", "value": f"{emails['delivery_rate']:g}%" if emails["sent"] else "-",
             "fill": emails["delivery_rate"], "note": f"{emails['sent']:,} emails sent"},
            {"label": "Ad success", "value": f"{ads['success']:.0f}%" if ads["weeks"] else "-", "fill": ads["success"],
             "note": f"{ads['weeks_won']} of {ads['weeks']} ad weeks made money"},
            {"label": "ROAS", "value": f"{ads['roas']:g}x" if ads["spend"] else "-",
             "fill": min(ads["roas"] / self.GOOD_ROAS * 100, 100), "note": f"sales per rupee, goal {self.GOOD_ROAS}x"},
            {"label": "Store reviews", "value": f"{reviews['average']:g}" if reviews["count"] else "-",
             "fill": reviews["average"] / 5 * 100, "note": f"out of 5, {reviews['count']} reviews"},
        ]

    # ---------- stock ----------
    @property
    def stock_units(self):
        return sum(p.stock for p in self.products)

    @property
    def stock_value(self):
        return sum(p.stock_value for p in self.products)

    def weekly_units(self, weeks=104):
        return Sale.weekly_units(self.__business_id, self.end, weeks)
