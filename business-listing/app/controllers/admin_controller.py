import math

from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import (ActivityLog, BuyerPreference, ConsultantReview, ContactMessage, Listing, Notification,
                        SupportTicket, User)
from app.models.services import BuyerMatcher


class AdminController(BaseController):
    """For administrators: people, the listings that wait for a check, and messages from the contact form."""

    PER_PAGE = 20

    def index(self):
        return self._render("admin/index.html", checks=Listing.check_counts(), people=User.count(),
                            waiting=Listing.for_checking()[:5], tickets=SupportTicket.counts()["open"],
                            messages=ContactMessage.latest(10))

    # ---------- people ----------
    def users(self):
        page = max(self._int_arg("page", 1), 1)
        query, role = request.args.get("q", "").strip()[:80], request.args.get("role", "")
        users, total = User.search(query, role, page, self.PER_PAGE)
        return self._render("admin/users.html", users=users, total=total, page=page, query=query, role=role,
                            roles={**User.ROLES, User.ADMIN: "Admin"}, pages=math.ceil(total / self.PER_PAGE))

    def set_active(self, user_id):
        """Suspends an account or opens it again. Administrators cannot lock each other or themselves out."""
        self._verify_csrf()
        user = User.find_by_id(user_id)
        if user is None:
            abort(404)
        if user.is_admin:
            abort(403)
        active = request.form.get("active") == "1"
        user.set_active(active)
        ActivityLog.record(g.user.id, "user_activate" if active else "user_suspend", self._client_ip(), user.email)
        flash("Account opened again." if active else "Account suspended.", "success")
        return redirect(url_for("admin.users"))

    # ---------- support and reviews ----------
    def support(self):
        status = request.args.get("status", "open")
        if status not in SupportTicket.STATUSES:
            status = "open"
        return self._render("admin/support.html", tickets=SupportTicket.queue(status), status=status,
                            statuses=SupportTicket.STATUSES, counts=SupportTicket.counts())

    def reviews(self):
        return self._render("admin/reviews.html", reviews=ConsultantReview.reported())

    def settle_review(self, review_id):
        self._verify_csrf()
        review = ConsultantReview.find_visible(review_id)
        if review is None:
            abort(404)
        hide = request.form.get("hide") == "1"
        review.settle(hide)
        flash("The review is hidden." if hide else "The review stays.", "success")
        return redirect(url_for("admin.reviews"))

    # ---------- listings ----------
    def listings(self):
        state = request.args.get("state", "pending")
        if state not in Listing.CHECKS:
            state = "pending"
        return self._render("admin/listings.html", listings=Listing.for_checking(state), state=state,
                            checks=Listing.CHECKS, counts=Listing.check_counts())

    def decide(self, listing_id):
        self._verify_csrf()
        listing = Listing.find_by_id(listing_id)
        if listing is None or listing.status == "draft":
            abort(404)
        approve = request.form.get("decision") == "approve"
        reason = request.form.get("reason", "").strip()
        if not approve and not 5 <= len(reason) <= 300:
            flash("Tell the seller why, in 5 to 300 characters.", "error")
            return redirect(url_for("admin.listings"))
        listing.decide(g.user.id, approve, reason)
        ActivityLog.record(g.user.id, "listing_approve" if approve else "listing_reject", self._client_ip(),
                           listing.title)
        Notification.send(listing.seller_id, "listing", "Your listing is approved" if approve
                          else "Your listing was not approved", url_for("listing.show", listing_id=listing.id),
                          listing.title)
        if approve and listing.status == "active":
            for wish, _ in BuyerMatcher.buyers_for(listing, BuyerPreference.others(listing.seller_id)):
                Notification.send(wish.user_id, "match", "A new business suits you",
                                  url_for("listing.show", listing_id=listing.id), listing.title)
        flash("Listing approved." if approve else "Listing rejected.", "success")
        return redirect(url_for("admin.listings"))
