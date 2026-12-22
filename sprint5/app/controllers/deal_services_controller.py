"""Payment and due diligence web workflows."""
import secrets
from werkzeug.utils import secure_filename
from pathlib import Path
from decimal import Decimal, InvalidOperation
from pathlib import Path
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_file, url_for
from app.controllers.base_controller import BaseController
from app.models.deal_services import DealServices

class DealServicesController(BaseController):
    ALLOWED_CURRENCIES = {"NPR", "USD"}
    def __init__(self):
        super().__init__()
        self.service = DealServices()

    def payment_page(self):
        denied = self.login_required()
        if denied: return denied
        try:
            rows = self.service.payments_for(self.get_current_user_id())
        except Exception:
            current_app.logger.exception("Payment history unavailable")
            rows = []
            flash("Payment history is temporarily unavailable. Check your MySQL connection.", "error")
        return render_template("payments.html", payments=rows, demo_mode=True)

    def create_payment(self):
        denied = self.login_required() or self.csrf_check("deals.payments")
        if denied: return denied
        description = request.form.get("description","").strip()[:180]
        currency = request.form.get("currency","NPR").upper()
        try:
            amount = Decimal(request.form.get("amount","0"))
            if not amount.is_finite() or amount <= 0 or amount > Decimal("9999999999"):
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            flash("Enter a valid positive payment amount.", "error")
            return redirect(url_for("deals.payment_page"))
        if not description or currency not in self.ALLOWED_CURRENCIES:
            flash("Please provide a description and a supported currency.", "error")
            return redirect(url_for("deals.payment_page"))
        ref = "BIZ-" + secrets.token_hex(6).upper()
        try:
            self.service.create_payment(self.get_current_user_id(), ref, description, amount, currency)
            flash("Payment request created. It is pending; no money has been collected.", "success")
        except Exception:
            current_app.logger.exception("Could not create payment request")
            flash("Could not create the payment request. Please try again.", "error")
        return redirect(url_for("deals.payment_page"))

    def payment_demo_action(self, payment_id):
        denied = self.login_required() or self.csrf_check("deals.payments")
        if denied: return denied
        # Demo state transitions are explicitly labelled; no external gateway is called.
        action = request.form.get("action")
        status = "paid" if action == "simulate_success" else "failed" if action == "simulate_failure" else None
        if not status:
            abort(400)
        try:
            payment = self.service.payment_for(self.get_current_user_id(), payment_id)
            if not payment: abort(404)
            self.service.update_payment_status(payment_id, self.get_current_user_id(), status)
            flash("DEMO payment marked " + status + ". This is not a real transaction.", "info")
        except Exception:
            current_app.logger.exception("Payment demo action failed")
            flash("Unable to update payment status.", "error")
        return redirect(url_for("deals.payment_page"))

    def receipt(self, payment_id):
        denied = self.login_required()
        if denied: return denied
        payment = self.service.payment_for(self.get_current_user_id(), payment_id)
        if not payment: abort(404)
        return render_template("receipt.html", payment=payment)

    def diligence_start(self, listing_id):
        denied = self.login_required() or self.role_required("buyer")
        if denied: return denied
        denied = self.csrf_check("browse.browse")
        if denied: return denied
        from app.models.business import Business
        listing = Business().find_visible(listing_id)
        if not listing: abort(404)
        seller_id = listing.get("seller_id")
        try:
            case = self.service.create_case(listing_id, self.get_current_user_id(), seller_id,
                                            "Due diligence — " + listing.get("name", "Business"))
            flash("Due diligence workspace created.", "success")
            return redirect(url_for("deals.diligence_detail", case_id=case["id"]))
        except Exception:
            current_app.logger.exception("Could not create diligence case")
            flash("Could not create the diligence workspace.", "error")
            return redirect(url_for("browse.detail", listing_id=listing_id))

    def diligence_list(self):
        denied = self.login_required()
        if denied: return denied
        # List view intentionally queries only cases belonging to the current user.
        from app.models.database import Database
        db = Database()
        try:
            if self.get_current_role() == "consultant":
                cases = db.fetch_all("SELECT * FROM diligence_cases ORDER BY created_at DESC")
            else:
                cases = db.fetch_all("""SELECT * FROM diligence_cases WHERE buyer_id=%s OR seller_id=%s
                    ORDER BY created_at DESC""",(self.get_current_user_id(),self.get_current_user_id()))
        finally:
            db.close()
        return render_template("diligence_list.html", cases=cases)

    def diligence_detail(self, case_id):
        denied = self.login_required()
        if denied: return denied
        case = self.service.case_for_user(case_id,self.get_current_user_id(),self.get_current_role())
        if not case: abort(404)
        items = self.service.items(case_id)
        done = sum(1 for item in items if item["is_complete"])
        progress = round(done / len(items) * 100) if items else 0
        return render_template("diligence_detail.html",case=case,items=items,progress=progress)

    def diligence_update(self, case_id, item_id):
        denied = self.login_required() or self.csrf_check("deals.diligence_detail",case_id=case_id)
        if denied: return denied
        case = self.service.case_for_user(case_id,self.get_current_user_id(),self.get_current_role())
        if not case: abort(404)
        if self.get_current_role() not in ("buyer","seller"): abort(403)
        complete = request.form.get("is_complete") == "1"
        evidence = request.files.get("evidence")
        evidence_path = None
        if evidence and evidence.filename:
            safe_name = secure_filename(evidence.filename)
            extension = Path(safe_name).suffix.lower()
            if extension not in {".pdf", ".png", ".jpg", ".jpeg", ".docx", ".xlsx"}:
                flash("Evidence must be PDF, PNG, JPG, DOCX or XLSX.", "error")
                return redirect(url_for("deals.diligence_detail",case_id=case_id))
            evidence_dir = Path(current_app.root_path) / "static" / "uploads" / "evidence"
            evidence_dir.mkdir(parents=True, exist_ok=True)
            stored_name = secrets.token_hex(12) + extension
            evidence.save(evidence_dir / stored_name)
            evidence_path = "uploads/evidence/" + stored_name
        self.service.update_item(case_id,item_id,complete,evidence_path)
        flash("Checklist item and evidence updated for authorised deal participants.", "success")
        return redirect(url_for("deals.diligence_detail",case_id=case_id))

    def diligence_review(self, case_id, item_id):
        denied = self.login_required() or self.csrf_check("deals.diligence_detail",case_id=case_id)
        if denied: return denied
        if self.get_current_role() != "consultant": abort(403)
        case = self.service.case_for_user(case_id,self.get_current_user_id(),"consultant")
        if not case: abort(404)
        note = request.form.get("reviewer_note","").strip()[:500]
        self.service.review_item(case_id,item_id,self.get_current_user_id(),note)
        flash("Consultant review saved.", "success")
        return redirect(url_for("deals.diligence_detail",case_id=case_id))

    def diligence_status(self, case_id):
        denied = self.login_required() or self.csrf_check("deals.diligence_detail",case_id=case_id)
        if denied: return denied
        if self.get_current_role() != "consultant": abort(403)
        case = self.service.case_for_user(case_id,self.get_current_user_id(),"consultant")
        if not case: abort(404)
        status = request.form.get("status")
        if status not in ("submitted","approved","needs_changes"): abort(400)
        self.service.update_case_status(case_id,status)
        flash("Due diligence case status updated.", "success")
        return redirect(url_for("deals.diligence_detail",case_id=case_id))

def register_deal_routes(app):
    bp = Blueprint("deals", __name__)
    c = DealServicesController()
    bp.add_url_rule("/payments", view_func=c.payment_page, methods=["GET"])
    bp.add_url_rule("/payments/create", view_func=c.create_payment, methods=["POST"])
    bp.add_url_rule("/payments/<int:payment_id>/demo", view_func=c.payment_demo_action, methods=["POST"])
    bp.add_url_rule("/payments/<int:payment_id>/receipt", view_func=c.receipt, methods=["GET"])
    bp.add_url_rule("/diligence", view_func=c.diligence_list, methods=["GET"])
    bp.add_url_rule("/businesses/<int:listing_id>/diligence/start", view_func=c.diligence_start, methods=["POST"])
    bp.add_url_rule("/diligence/<int:case_id>", view_func=c.diligence_detail, methods=["GET"])
    bp.add_url_rule("/diligence/<int:case_id>/items/<int:item_id>", view_func=c.diligence_update, methods=["POST"])
    bp.add_url_rule("/diligence/<int:case_id>/items/<int:item_id>/review", view_func=c.diligence_review, methods=["POST"])
    bp.add_url_rule("/diligence/<int:case_id>/status", view_func=c.diligence_status, methods=["POST"])
    app.register_blueprint(bp)
    return bp

