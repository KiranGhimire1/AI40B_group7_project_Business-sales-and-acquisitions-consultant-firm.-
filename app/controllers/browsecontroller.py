from decimal import Decimal, InvalidOperation
from math import ceil
from urllib.parse import urlencode

from flask import current_app, render_template, request

from app.controllers.base_controller import BaseController
from app.models.business import Business

class BrowseController(BaseController):
    """Browse Business: list, live search and the business profile page."""

    PER_PAGE = 12
    TEXT_KEYS = ("q", "industry", "location")
    NUMBER_KEYS = ("price_min", "price_max", "revenue_min", "revenue_max")

    def __init__(self):
        super().__init__()
        self.__business = Business()

    def browse(self):
        """GET /businesses : the full page (filters + results)."""
        denied = self.require_login()
        if denied:
            return denied
        context = self.__search_context()
        try:
            context["industries"] = self.__business.industries()
        except Exception:
            current_app.logger.exception("Browse: could not load industries")
            context.update(db_error=True, industries=[])
        status = 503 if context["db_error"] else 200
        return render_template("browse.html", **context), status

    def results(self):
        """GET /businesses/results : only the results block (browse.js swaps it in without a reload)."""
        if self.current_user() is None:
            return "", 401
        context = self.__search_context()
        status = 503 if context["db_error"] else 200
        return render_template("_browse_results.html", **context), status

    def detail(self, listing_id):
        """GET /businesses/<id> : one business."""
        denied = self.require_login()
        if denied:
            return denied
        try:
            row = self.__business.find_visible(listing_id)
        except Exception:
            current_app.logger.exception("Browse: could not load listing %s", listing_id)
            return render_template("business_detail.html", db_error=True, item=None), 503
        if row is None:
            return render_template("business_detail.html", db_error=False, item=None), 404
        return render_template("business_detail.html", db_error=False, item=self.__present(row))

    # ---------------------------------------------------------- helpers
    @staticmethod
    def __to_decimal(value):
        value = (value or "").strip().replace(",", "")
        if not value:
            return None
        try:
            number = Decimal(value)
        except InvalidOperation:
            return None
        return number if number.is_finite() and number >= 0 else None

    def __search_context(self):
        args = request.args
        shown = {key: args.get(key, "").strip()[:100] for key in self.TEXT_KEYS + self.NUMBER_KEYS}
        filters = {key: shown[key] for key in self.TEXT_KEYS}
        filters.update({key: self.__to_decimal(shown[key]) for key in self.NUMBER_KEYS})

        sort = args.get("sort", "newest")
        if sort not in Business.SORTS:
            sort = "newest"
        page = min(max(args.get("page", 1, type=int), 1), 10000)

        context = dict(db_error=False, items=[], total=0, page=1, pages=1, filters=shown, sort=sort,
                       has_filters=any(shown.values()), prev_query="", next_query="")
        try:
            rows, total = self.__business.search(filters, sort, page, self.PER_PAGE)
            pages = max(ceil(total / self.PER_PAGE), 1)
            if page > pages:
                page = pages
                rows, total = self.__business.search(filters, sort, page, self.PER_PAGE)
        except Exception:
            current_app.logger.exception("Browse: database query failed")
            context["db_error"] = True
            return context

        base = {key: value for key, value in shown.items() if value}
        if sort != "newest":
            base["sort"] = sort
        context.update(
            items=[self.__present(row) for row in rows], total=total, page=page, pages=pages,
            prev_query=urlencode({**base, "page": page - 1}), next_query=urlencode({**base, "page": page + 1}),
        )
        return context

    def __present(self, row):
        """Turn a database row into the text the page shows (money format and price-vs-estimate bar)."""
        ask, est = row["asking_price"], row["estimated_value"]
        revenue, profit = row["revenue"], row["profit"]
        item = {
            "id": row["id"], "name": row["name"], "industry": row["industry"],
            "location": row["location"], "description": row["description"],
            "ask": self.money_short(ask), "revenue": self.money_short(revenue), "profit": self.money_short(profit),
            "ask_full": self.money_full(ask), "revenue_full": self.money_full(revenue),
            "profit_full": self.money_full(profit), "estimated_full": self.money_full(est),
            "margin": None, "multiple": None, "gauge": None,
        }
        if revenue and profit is not None and revenue > 0:
            item["margin"] = f"{float(profit) / float(revenue) * 100:.0f}%"
        if profit and profit > 0:
            item["multiple"] = f"{float(ask) / float(profit):.1f}x"
        if est and est > 0:
            ratio = float(ask) / float(est)
            diff = round(abs(ratio - 1) * 100)
            under = ratio <= 1
            item["gauge"] = {
                "state": "under" if under else "over",
                "width": round(min(ratio / 1.5, 1) * 100, 1),     # the marker (estimate) sits at 66.7%
                "text": "Priced at the estimate" if diff == 0 else f"{diff}% {'below' if under else 'above'} estimate",
            }
        return item
