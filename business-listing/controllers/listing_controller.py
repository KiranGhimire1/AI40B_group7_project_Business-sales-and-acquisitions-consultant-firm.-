import math

from flask import abort, current_app, flash, g, redirect, render_template, request, url_for

from controllers.base_controller import BaseController
from models import (ActivityLog, Benchmark, Business, Category, FinancialRecord, Inquiry,
                    Listing, WatchlistItem)
from services import ValuationEngine
from utils.validators import Validator


class ListingController(BaseController):
    """Marketplace: browse/search listings, create & manage your own, watchlist, inquiries."""

    NAME = "listing"

    def _register_routes(self):
        need_login = self._login_required
        self._route("/listings", "index", self.index)
        self._route("/api/listings", "search", self.search)
        self._route("/listings/<int:listing_id>", "show", self.show)
        self._route("/listings/new", "create", need_login(self.create), ("GET", "POST"))
        self._route("/listings/<int:listing_id>/edit", "edit", need_login(self.edit), ("GET", "POST"))
        self._route("/listings/<int:listing_id>/delete", "delete", need_login(self.delete), ("POST",))
        self._route("/listings/<int:listing_id>/inquire", "inquire", need_login(self.inquire), ("POST",))
        self._route("/api/listings/<int:listing_id>/watch", "watch", need_login(self.watch), ("POST",))
        self._route("/my-listings", "mine", need_login(self.mine))
        self._route("/watchlist", "watchlist", need_login(self.watchlist))
        self._route("/inquiries", "inquiries", need_login(self.inquiries))

    # ---------- helpers ----------
    @staticmethod
    def _per_page():
        return current_app.config["LISTINGS_PER_PAGE"]

    @staticmethod
    def _watched_ids():
        return WatchlistItem.listing_ids_for(g.user.id) if g.user else set()

    def _filters(self):
        return {
            "query": request.args.get("q", "").strip()[:80],
            "category_id": self._int_arg("category"),
            "sort": request.args.get("sort", "newest"),
            "page": max(self._int_arg("page", 1), 1),
            "min_price": self._float_arg("min_price"),
            "max_price": self._float_arg("max_price"),
        }

    def _run_search(self):
        filters = self._filters()
        per_page = self._per_page()
        listings, total = Listing.search(per_page=per_page, **filters)
        pages = max(math.ceil(total / per_page), 1)
        return filters, listings, total, pages

    @staticmethod
    def _load(listing_id):
        listing = Listing.find_by_id(listing_id)
        if listing is None:
            abort(404)
        return listing

    def _load_visible(self, listing_id):
        """Drafts are private: to everyone but the owner they do not exist."""
        listing = self._load(listing_id)
        if listing.status == "draft" and not listing.is_owned_by(g.user):
            abort(404)
        return listing

    def _load_own(self, listing_id):
        listing = self._load(listing_id)
        if not listing.is_owned_by(g.user):
            abort(403)
        return listing

    # ---------- marketplace ----------
    def index(self):
        filters, listings, total, pages = self._run_search()
        return self._render("listings/index.html", listings=listings, total=total, pages=pages,
                            filters=filters, categories=Category.all(), watched=self._watched_ids(),
                            sorts=Listing.SORTS)

    def search(self):
        """JSON for the live search: rendered card HTML + counts (one template for both)."""
        filters, listings, total, pages = self._run_search()
        html = render_template("partials/_listing_grid.html", listings=listings, watched=self._watched_ids())
        return self._ok(html=html, total=total, page=filters["page"], pages=pages)

    def show(self, listing_id):
        listing = self._load_visible(listing_id)
        if not listing.is_owned_by(g.user):
            listing.add_view()
        return self._render("listings/show.html", listing=listing, similar=Listing.similar(listing),
                            watched=self._watched_ids())

    # ---------- create / edit / delete ----------
    @staticmethod
    def _prefill_from_business(user):
        """"Prepare Exit Plan" on the dashboard opens the form filled from the owner's business data."""
        business = Business.for_owner(user.id)
        if business is None:
            return {}
        engine = ValuationEngine(business, FinancialRecord.history_for(business.id),
                                 Benchmark.for_category(business.category_id))
        latest = engine.latest
        return {
            "title": business.name, "category_id": business.category_id, "location": business.location,
            "year_established": business.founded_year or "",
            "annual_revenue": f"{latest.revenue:.0f}" if latest else "",
            "ebitda": f"{latest.ebitda:.0f}" if latest else "",
            "asking_price": f"{engine.valuation():.0f}" if latest else "",
            "status": "draft",
            "summary": f"Established {business.category_name.lower()} business in {business.location} "
                       f"with {engine.multiple():.1f}x EBITDA valuation.",
        }

    def _form_page(self, form, errors, listing=None, status=200):
        return self._render("listings/form.html", form=form, errors=errors, listing=listing,
                            categories=Category.all(), statuses=Listing.STATUSES), status

    def create(self):
        if request.method == "GET":
            form = self._prefill_from_business(g.user) if request.args.get("from") == "business" else {}
            form.setdefault("status", "active")
            return self._form_page(form, {})

        self._verify_csrf()
        form = request.form.to_dict()
        errors = Validator.listing(form, Category.ids())
        if errors:
            return self._form_page(form, errors, status=400)
        listing = Listing.create(g.user.id, form)
        ActivityLog.record(g.user.id, "listing_create", self._client_ip(), listing.title)
        flash("Listing published." if listing.status == "active" else "Listing saved.", "success")
        return redirect(url_for("listing.show", listing_id=listing.id))

    def edit(self, listing_id):
        listing = self._load_own(listing_id)
        if request.method == "GET":
            form = {key: getattr(listing, key) for key in Listing.EDITABLE}
            form["description"] = listing.description
            return self._form_page(form, {}, listing)

        self._verify_csrf()
        form = request.form.to_dict()
        errors = Validator.listing(form, Category.ids())
        if errors:
            return self._form_page(form, errors, listing, 400)
        listing.update(form)
        ActivityLog.record(g.user.id, "listing_update", self._client_ip(), form.get("title"))
        flash("Listing updated.", "success")
        return redirect(url_for("listing.show", listing_id=listing.id))

    def delete(self, listing_id):
        self._verify_csrf()
        listing = self._load_own(listing_id)
        listing.delete()
        ActivityLog.record(g.user.id, "listing_delete", self._client_ip(), listing.title)
        flash("Listing deleted.", "info")
        return redirect(url_for("listing.mine"))

    # ---------- buyer actions ----------
    def watch(self, listing_id):
        self._verify_csrf()
        self._load_visible(listing_id)
        saved = WatchlistItem.toggle(g.user.id, listing_id)
        return self._ok(saved=saved, message="Saved to your watchlist." if saved else "Removed from watchlist.")

    def inquire(self, listing_id):
        self._verify_csrf()
        listing = self._load_visible(listing_id)
        if listing.is_owned_by(g.user):
            return self._fail(message="You cannot send an inquiry to your own listing.")
        data = self._input()
        errors = Validator.inquiry(data)
        if errors:
            return self._fail(errors)
        Inquiry.create(listing.id, g.user.id, data["message"])
        ActivityLog.record(g.user.id, "inquiry_sent", self._client_ip(), listing.title)
        return self._ok(message=f"Message sent to {listing.seller_name}.")

    # ---------- personal lists ----------
    def mine(self):
        return self._render("listings/mine.html", listings=Listing.by_seller(g.user.id))

    def watchlist(self):
        listings = WatchlistItem.listings_for(g.user.id)
        return self._render("watchlist.html", listings=listings, watched={l.id for l in listings})

    def inquiries(self):
        received = Inquiry.received_by(g.user.id)
        sent = Inquiry.sent_by(g.user.id)
        page = self._render("inquiries.html", received=received, sent=sent)
        Inquiry.mark_all_read(g.user.id)  # after rendering, so "new" badges show once
        return page
