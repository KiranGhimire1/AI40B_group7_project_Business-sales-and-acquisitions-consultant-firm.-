from datetime import date, timedelta

from flask import Response, abort, g, request

from app.controllers.base_controller import BaseController
from app.models import Business, Sale
from app.models.services.business_report import BusinessReport
from app.models.utils.clock import nepal_now


class ReportController(BaseController):
    """Sales, profit and valuation reports of the person's own business, to read, print or download."""

    @staticmethod
    def _period(business, today):
        """(first, last, what is wrong). Without a choice: the last 30 days up to the last sale."""
        end = min(Sale.last_day(business.id) or today, today)
        usual = end - timedelta(days=29), end
        if not (request.args.get("from") or request.args.get("to")):
            return *usual, None
        try:
            first, last = (date.fromisoformat(request.args.get(key, "")) for key in ("from", "to"))
        except ValueError:
            return *usual, "Choose both days."
        if not 2000 <= first.year or last > today:
            return *usual, "Choose days up to today."
        if first > last:
            return *usual, "The first day must come before the last day."
        if (last - first).days >= BusinessReport.MAX_DAYS:
            return *usual, "Choose a period of up to two years."
        return first, last, None

    def index(self):
        business, today = Business.for_owner(g.user.id), nepal_now().date()
        if business is None:
            return self._render("reports/index.html", report=None)
        first, last, problem = self._period(business, today)
        return self._render("reports/index.html", report=BusinessReport(business, first, last), problem=problem,
                            periods=BusinessReport.periods(today), today=today)

    def download(self):
        business = Business.for_owner(g.user.id)
        if business is None:
            abort(404)
        first, last, problem = self._period(business, nepal_now().date())
        if problem:
            abort(400, problem)
        return Response(BusinessReport(business, first, last).csv(), mimetype="text/csv", headers={
            "Content-Disposition": f"attachment; filename=bizznalatics-report-{first}-to-{last}.csv"})
