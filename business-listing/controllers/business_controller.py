from flask import g

from controllers.base_controller import BaseController
from models import ActivityLog, Business, Category, FinancialRecord, RevenueStream
from utils.validators import Validator


class BusinessController(BaseController):
    """"My Business": the owner's company details, yearly financials and revenue streams.
    This is the data the valuation dashboard is calculated from."""

    NAME = "business"

    def _register_routes(self):
        need_login = self._login_required
        self._route("/business", "index", need_login(self.index))
        self._route("/business/save", "save", need_login(self.save), ("POST",))
        self._route("/business/financials", "save_year", need_login(self.save_year), ("POST",))
        self._route("/business/financials/<int:year>/delete", "delete_year",
                    need_login(self.delete_year), ("POST",))
        self._route("/business/streams", "add_stream", need_login(self.add_stream), ("POST",))
        self._route("/business/streams/<int:stream_id>/delete", "delete_stream",
                    need_login(self.delete_stream), ("POST",))

    @staticmethod
    def _business_or_none():
        return Business.for_owner(g.user.id)

    def _require_business(self):
        business = self._business_or_none()
        if business is None:
            return None, self._fail(message="Save your business details first.", status=409)
        return business, None

    def _log(self, detail):
        ActivityLog.record(g.user.id, "business_update", self._client_ip(), detail)

    # ---------- page ----------
    def index(self):
        business = self._business_or_none()
        history = FinancialRecord.history_for(business.id) if business else []
        streams = RevenueStream.for_business(business.id) if business else []
        return self._render("business.html", business=business, history=list(reversed(history)),
                            streams=streams, categories=Category.all())

    # ---------- JSON actions ----------
    def save(self):
        self._verify_csrf()
        data = self._input()
        valid_category_ids = Category.ids()
        errors = Validator.business(data, valid_category_ids)
        if errors:
            return self._fail(errors)

        business = Business.save_for_owner(
            g.user.id, data, valid_category_ids
        )
        self._log("details")
        return self._ok(message="Business details saved.", business=business.to_dict(), reload=True)

    def save_year(self):
        self._verify_csrf()
        business, error = self._require_business()
        if error:
            return error
        data = self._input()
        errors = Validator.financials(data)
        if errors:
            return self._fail(errors)
        year = FinancialRecord.upsert(business.id, data)
        self._log(f"financials {year}")
        return self._ok(message=f"{year} figures saved.", reload=True)

    def delete_year(self, year):
        self._verify_csrf()
        business, error = self._require_business()
        if error:
            return error
        if not FinancialRecord.delete_year(business.id, year):
            return self._fail(message="That year was not found.", status=404)
        self._log(f"removed {year}")
        return self._ok(message=f"{year} removed.", reload=True)

    def add_stream(self):
        self._verify_csrf()
        business, error = self._require_business()
        if error:
            return error
        data = self._input()
        errors = Validator.revenue_stream(data)
        if errors:
            return self._fail(errors)
        RevenueStream.add(business.id, data)
        self._log("revenue stream")
        return self._ok(message="Revenue stream added.", reload=True)

    def delete_stream(self, stream_id):
        self._verify_csrf()
        business, error = self._require_business()
        if error:
            return error
        if not RevenueStream.remove(business.id, stream_id):
            return self._fail(message="Stream not found.", status=404)
        return self._ok(message="Revenue stream removed.", reload=True)
