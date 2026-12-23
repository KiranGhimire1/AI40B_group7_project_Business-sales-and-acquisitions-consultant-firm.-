from datetime import date

from flask import g

from controllers.base_controller import BaseController
from models import ActivityLog, AdSpend, Business, EmailCampaign, Product, Sale, StoreReview
from utils.validators import Validator


class RecordsController(BaseController):
    """Sales & Stock: where the owner enters products, sales, adverts, emails and store reviews.
    Home, the dashboard and the assistant are all worked out from these."""

    NAME = "records"

    def _register_routes(self):
        need_login = self._login_required
        self._route("/records", "index", need_login(self.index))
        for name in ("product", "sale", "restock", "ads", "emails", "review"):
            self._route(f"/records/{name}", name, need_login(self._action(getattr(self, f"_add_{name}"))), ("POST",))

    @staticmethod
    def _action(add):
        """Wraps one kind of record with the steps they all share: security check, business, saving, logging."""
        def view():
            BaseController._verify_csrf()
            business = Business.for_owner(g.user.id)
            if business is None:
                return BaseController._fail(message="Save your business details on My Business first.", status=409)
            errors, message = add(business.id, BaseController._input())
            if errors:
                return BaseController._fail(errors)
            ActivityLog.record(g.user.id, "business_update", BaseController._client_ip(), message.rstrip("."))
            return BaseController._ok(message=message, reload=True)
        return view

    def index(self):
        business = Business.for_owner(g.user.id)
        return self._render("records.html", business=business, today=date.today().isoformat(),
                            products=Product.for_business(business.id) if business else [],
                            channels=Sale.CHANNELS, payments=Sale.PAYMENTS, platforms=Sale.AD_CHANNELS)

    @staticmethod
    def _product_ids(business_id):
        return [p.id for p in Product.for_business(business_id)]

    # ---------- one method per form: returns (errors, message) ----------
    def _add_product(self, business_id, data):
        errors = Validator.product(data)
        if not errors:
            Product.save(business_id, data)
        return errors, "Product saved."

    def _add_restock(self, business_id, data):
        errors = Validator.restock(data, self._product_ids(business_id))
        if not errors:
            Product.restock(business_id, int(data["product_id"]), Validator.to_number(data["quantity"], whole=True))
        return errors, "Stock added."

    def _add_sale(self, business_id, data):
        errors = Validator.sale(data, self._product_ids(business_id), Sale.CHANNELS, Sale.PAYMENTS)
        if not errors:
            left = Sale.record(business_id, data)
            if left is not None:
                errors["quantity"] = f"Only {left:,} left in stock."
        return errors, "Sale saved."

    def _add_ads(self, business_id, data):
        errors = Validator.ad_spend(data, Sale.AD_CHANNELS)
        if not errors:
            AdSpend.add(business_id, data)
        return errors, "Advert spending saved."

    def _add_emails(self, business_id, data):
        errors = Validator.email_campaign(data)
        if not errors:
            EmailCampaign.add(business_id, data)
        return errors, "Email campaign saved."

    def _add_review(self, business_id, data):
        errors = Validator.store_review(data)
        if not errors:
            StoreReview.add(business_id, data)
        return errors, "Review saved."
