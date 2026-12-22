from flask import abort, g

from controllers.base_controller import BaseController
from models import (ActivityLog, Benchmark, Business, FinancialRecord, Inquiry, Listing,
                    RevenueStream, TipAction, WatchlistItem)
from services import TipEngine, ValuationEngine


class DashboardController(BaseController):
    """Valuation dashboard: Enterprise valuation, performance charts, benchmarks and deal fixes."""

    NAME = "dashboard"

    def _register_routes(self):
        self._route("/dashboard", "index", self._login_required(self.index))
        self._route("/api/dashboard", "data", self._login_required(self.data))
        self._route("/api/tips/<code>/toggle", "toggle_tip", self._login_required(self.toggle_tip), ("POST",))

    # ---------- building the page data ----------
    @staticmethod
    def _build(user):
        """Everything the dashboard needs, as one JSON-ready dict (or None if no business yet)."""
        business = Business.for_owner(user.id)
        if business is None:
            return None
        engine = ValuationEngine(business, FinancialRecord.history_for(business.id),
                                 Benchmark.for_category(business.category_id))
        tip_engine = TipEngine(engine, TipAction.applied_codes(user.id))
        tips = tip_engine.tips()
        data = engine.summary()
        data["streams"] = [s.to_dict() for s in RevenueStream.for_business(business.id)]
        data["tips"] = tips
        data["potential_valuation"] = tip_engine.potential_valuation(tips)
        return data

    @staticmethod
    def _side_stats(user):
        my_listings = Listing.by_seller(user.id)
        return {
            "my_listings": len(my_listings),
            "listing_views": sum(l.views for l in my_listings),
            "watchlist": len(WatchlistItem.listing_ids_for(user.id)),
            "unread": Inquiry.unread_count(user.id),
        }

    # ---------- actions ----------
    def index(self):
        return self._render("dashboard.html", data=self._build(g.user), side=self._side_stats(g.user))

    def data(self):
        payload = self._build(g.user)
        if payload is None:
            return self._fail(message="Add your business data first.", status=404)
        return self._ok(data=payload)

    def toggle_tip(self, code):
        self._verify_csrf()
        if not TipEngine.valid_code(code):
            abort(404)
        applied = TipAction.toggle(g.user.id, code)
        if applied:
            ActivityLog.record(g.user.id, "tip_applied", self._client_ip(), code)
        return self._ok(applied=applied, data=self._build(g.user),
                        message="Fix added to your exit plan." if applied else "Fix removed.")
