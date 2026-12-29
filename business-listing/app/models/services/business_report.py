import csv
import io
from datetime import timedelta

from app.models import Benchmark, FinancialRecord, Sale
from app.models.services.sales_report import SalesReport
from app.models.services.valuation import ValuationEngine


class BusinessReport:
    """Sales, profit and valuation between two days, as tables for the page, the printer and a CSV file.

    A column is (name, kind). The kind says how the page writes the value: text, money, number, percent or multiple.
    """

    MAX_DAYS = 731

    def __init__(self, business, first, last):
        self.__business = business
        self.__first = first
        self.__last = last
        self.__sales = SalesReport(business.id, (last - first).days + 1, last)

    first = property(lambda self: self.__first)
    last = property(lambda self: self.__last)
    business = property(lambda self: self.__business)

    @property
    def has_sales(self):
        return self.__sales.total()["units"] > 0

    @property
    def headline(self):
        """(name, value, growth in percent against the same number of days before)"""
        sales = self.__sales
        return [("Sales", sales.total()["revenue"], sales.change("revenue")),
                ("Cost of goods", sales.cost_of_goods, None), ("Adverts", sales.ads["spend"], None),
                ("Profit", sales.profit, sales.profit_change)]

    def tables(self):
        """[(title, columns, rows)] without the empty ones."""
        tables = [self.__days(), self.__products(), self.__channels(), self.__payments(), self.__adverts(), self.__valuation()]
        return [table for table in tables if table[2]]

    def __days(self):
        """One row for a day, or for a month when the period is long."""
        by_month = (self.__last - self.__first).days > 62
        rows = {}
        for day in Sale.daily(self.__business.id, self.__first, self.__last):
            name = f"{day['sold_on']:%b %Y}" if by_month else f"{day['sold_on']:%d %b %Y}"
            row = rows.setdefault(name, [name, 0, 0, 0])
            for place, key in enumerate(("units", "revenue", "profit"), 1):
                row[place] += day[key]
        return ("Sales by month" if by_month else "Sales by day", (("Month" if by_month else "Day", "text"),
                ("Units", "number"), ("Sales", "money"), ("Profit before adverts", "money")), list(rows.values()))

    def __products(self):
        rows = [[r["product"].name, r["units"], r["revenue"], r["adverts"], r["profit"]]
                for r in reversed(self.__sales.product_profits())]
        return ("Products", (("Product", "name"), ("Units", "number"), ("Sales", "money"), ("Adverts (estimate)", "money"),
                             ("Profit", "money")), rows)

    @staticmethod
    def __shares(title, name, parts):
        return (title, ((name, "text"), ("Units", "number"), ("Sales", "money"), ("Share of sales", "percent")),
                [[p["name"], p["units"], p["revenue"], p["share"]] for p in parts])

    def __channels(self):
        return self.__shares("Where the sales came from", "Channel", self.__sales.channels)

    def __payments(self):
        return self.__shares("How customers paid", "Payment method", self.__sales.payments)

    def __adverts(self):
        return ("Adverts", (("Platform", "text"), ("Cost", "money"), ("Sales", "money"), ("Sales for each rupee", "multiple"),
                            ("Profit", "money")),
                [[p["name"], p["spend"], p["revenue"], p["roas"], p["profit"]] for p in self.__sales.ad_platforms])

    def __valuation(self):
        engine = ValuationEngine(self.__business, FinancialRecord.history_for(self.__business.id),
                                 Benchmark.for_category(self.__business.category_id))
        return ("Value of the business", (("Fiscal year", "text"), ("Revenue", "money"), ("EBITDA", "money"),
                                          ("Estimated value", "money")),
                [[str(y["year"]), y["revenue"], y["ebitda"], y["valuation"]] for y in engine.trend()])

    # ---------- CSV ----------
    @staticmethod
    def __safe(value):
        """Excel runs text that starts like a formula. A quote in front keeps it text."""
        return f"'{value}" if isinstance(value, str) and value[:1] in "=+-@\t\r" and value else value

    def csv(self):
        out = io.StringIO()
        write = csv.writer(out).writerow
        write([self.__safe(self.__business.name)])
        write(["Report", self.__first.isoformat(), self.__last.isoformat()])
        write([])
        write(["Summary", "Rs", "Change %"])
        for name, value, change in self.headline:
            write([name, round(value, 2), "" if change is None else change])
        for title, columns, rows in self.tables():
            write([])
            write([title])
            write([name for name, _ in columns])
            for row in rows:
                write([self.__safe(round(value, 2) if isinstance(value, float) else value) for value in row])
        return "\ufeff" + out.getvalue()  # the mark in front makes Excel read it as UTF-8

    @classmethod
    def periods(cls, today):
        """The periods with a button of their own: {name: (first, last)}"""
        month = today.replace(day=1)
        last_month = month - timedelta(days=1)
        return {"This month": (month, today), "Last month": (last_month.replace(day=1), last_month),
                "Last 90 days": (today - timedelta(days=89), today), "Last 12 months": (today - timedelta(days=364), today)}
