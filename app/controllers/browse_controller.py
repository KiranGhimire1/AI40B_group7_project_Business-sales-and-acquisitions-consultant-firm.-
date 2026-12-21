"""
============================================================
  OOP Concept: INHERITANCE & COMPOSITION (Browse Controller)
============================================================
  - BrowseController INHERITS from BaseController.
  - It USES a Business model (and the BuyerMatcher to show
    "how well this business suits you"): Composition.
  - Private methods (__search_context) are only for this class.
============================================================
"""

from math import ceil
from urllib.parse import urlencode

from flask import current_app, render_template, request

from app.controllers.base_controller import BaseController
from app.models.business import Business
from app.models.buyer_matcher import BuyerMatcher
from app.models.due_diligence_checklist import DueDiligenceChecklist


class BrowseController(BaseController):
    """Browse Business: list, live search and the business profile page."""

    PER_PAGE = 12
    TEXT_KEYS = ("q", "industry", "location")
    NUMBER_KEYS = ("price_min", "price_max", "revenue_min", "revenue_max")

    def __init__(self):
        super().__init__()
        self.business_model = Business()
        self.matcher = BuyerMatcher()
        self.checklist_model = DueDiligenceChecklist()

    def browse(self):
        """GET /businesses : the full page (filters + results)."""
        denied = self.login_required()
        if denied:
            return denied
        context = self.__search_context()
        try:
            context["industries"] = self.business_model.industries()
        except Exception:
            current_app.logger.exception("Browse: could not load industries")
            context.update(db_error=True, industries=[])
        status = 503 if context["db_error"] else 200
        return render_template("browse.html", **context), status

    def results(self):
        """GET /businesses/results : only the results block (browse.js swaps it in without a reload)."""
        if not self.is_logged_in():
            return "", 401
        context = self.__search_context()
        status = 503 if context["db_error"] else 200
        return render_template("_browse_results.html", **context), status

    def detail(self, listing_id):
        """GET /businesses/<id> : one business."""
        denied = self.login_required()
        if denied:
            return denied
        try:
            row = self.business_model.find_visible(listing_id)
            match, checklist = None, None
            can_diligence = self.get_current_role() in ("buyer", "consultant", "admin")
            if row is not None and self.get_current_role() == "buyer":
                match = self.matcher.score_for_buyer(self.get_current_user_id(), row)
            if row is not None and can_diligence:
                checklist = self.checklist_model.find_for_user_and_business(self.get_current_user_id(), listing_id)
        except Exception:
            current_app.logger.exception("Browse: could not load listing %s", listing_id)
            return render_template("business_detail.html", db_error=True, item=None, match=None, checklist=None, can_diligence=False), 503
        if row is None:
            return render_template("business_detail.html", db_error=False, item=None, match=None, checklist=None, can_diligence=False), 404
        return render_template("business_detail.html", db_error=False, item=self.present_business(row), match=match,
                               checklist=checklist, can_diligence=can_diligence)

    # ---------------------------------------------------------- helpers
    def __search_context(self):
        args = request.args
        shown = {key: args.get(key, "").strip()[:100] for key in self.TEXT_KEYS + self.NUMBER_KEYS}
        filters = {key: shown[key] for key in self.TEXT_KEYS}
        filters.update({key: self.to_decimal(shown[key]) for key in self.NUMBER_KEYS})

        sort = args.get("sort", "newest")
        if sort not in Business.SORTS:
            sort = "newest"
        page = min(max(args.get("page", 1, type=int), 1), 10000)

        context = dict(db_error=False, items=[], total=0, page=1, pages=1, filters=shown, sort=sort,
                       has_filters=any(shown.values()), prev_query="", next_query="")
        try:
            rows, total = self.business_model.search(filters, sort, page, self.PER_PAGE)
            pages = max(ceil(total / self.PER_PAGE), 1)
            if page > pages:
                page = pages
                rows, total = self.business_model.search(filters, sort, page, self.PER_PAGE)
        except Exception:
            current_app.logger.exception("Browse: database query failed")
            context["db_error"] = True
            return context

        base = {key: value for key, value in shown.items() if value}
        if sort != "newest":
            base["sort"] = sort
        context.update(
            items=[self.present_business(row) for row in rows], total=total, page=page, pages=pages,
            prev_query=urlencode({**base, "page": page - 1}), next_query=urlencode({**base, "page": page + 1}),
        )
        return context
