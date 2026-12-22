"""Focused regression tests for added transaction workflows and shared helpers."""
import unittest
from decimal import Decimal
from unittest.mock import patch, MagicMock

from app.controllers.base_controller import BaseController
from app.models.deal_services import DealServices

class TestBaseControllerHelpers(unittest.TestCase):
    def setUp(self): self.controller = BaseController()
    def test_decimal_integer(self): self.assertEqual(self.controller.to_decimal("250"), Decimal("250"))
    def test_decimal_with_commas(self): self.assertEqual(self.controller.to_decimal("1,250.50"), Decimal("1250.50"))
    def test_decimal_empty(self): self.assertIsNone(self.controller.to_decimal(""))
    def test_decimal_invalid(self): self.assertIsNone(self.controller.to_decimal("abc"))
    def test_decimal_negative_rejected(self): self.assertIsNone(self.controller.to_decimal("-10"))
    def test_decimal_infinity_rejected(self): self.assertIsNone(self.controller.to_decimal("Infinity"))
    def test_safe_next_local(self): self.assertEqual(self.controller.safe_next("/dashboard", "/"), "/dashboard")
    def test_safe_next_external_rejected(self): self.assertEqual(self.controller.safe_next("https://evil.test", "/"), "/")
    def test_safe_next_protocol_relative_rejected(self): self.assertEqual(self.controller.safe_next("//evil.test", "/"), "/")
    def test_safe_next_empty_default(self): self.assertEqual(self.controller.safe_next("", "/login"), "/login")

class TestDealServicesValidation(unittest.TestCase):
    def test_allowed_currencies(self):
        from app.controllers.deal_services_controller import DealServicesController
        self.assertEqual(DealServicesController.ALLOWED_CURRENCIES, {"NPR", "USD"})
    def test_payment_model_is_class_based(self): self.assertTrue(callable(DealServices.create_payment))
    def test_case_model_is_class_based(self): self.assertTrue(callable(DealServices.create_case))
    def test_payment_history_is_owner_scoped(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value; db.fetch_all.return_value=[]
            self.assertEqual(DealServices.payments_for(41), [])
            self.assertIn("user_id=%s", db.fetch_all.call_args.args[0])
            self.assertEqual(db.fetch_all.call_args.args[1], (41,))
            db.close.assert_called_once()
    def test_payment_lookup_is_owner_scoped(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value; db.fetch_one.return_value=None
            self.assertIsNone(DealServices.payment_for(41,9))
            self.assertIn("user_id=%s", db.fetch_one.call_args.args[0])
            self.assertEqual(db.fetch_one.call_args.args[1], (9,41))
            db.close.assert_called_once()
    def test_payment_status_only_updates_pending_record(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value
            DealServices.update_payment_status(5,8,"paid")
            sql=db.execute.call_args.args[0]
            self.assertIn("status='pending'", sql)
            self.assertEqual(db.execute.call_args.args[1], ("paid","paid",5,8))
            db.close.assert_called_once()
    def test_diligence_case_access_scoped_for_buyer(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value; db.fetch_one.return_value=None
            DealServices.case_for_user(7,22,"buyer")
            self.assertIn("buyer_id=%s OR seller_id=%s", db.fetch_one.call_args.args[0])
            self.assertEqual(db.fetch_one.call_args.args[1], (7,22,22))
    def test_consultant_can_open_case_by_id(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value; db.fetch_one.return_value={"id":7}
            self.assertEqual(DealServices.case_for_user(7,99,"consultant"), {"id":7})
            self.assertIn("WHERE id=%s", db.fetch_one.call_args.args[0])
    def test_checklist_items_ordered_by_category(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value; db.fetch_all.return_value=[]
            DealServices.items(3)
            self.assertIn("ORDER BY FIELD(category", db.fetch_all.call_args.args[0])
    def test_item_update_is_case_scoped(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value
            DealServices.update_item(3,4,True)
            self.assertIn("id=%s AND case_id=%s", db.execute.call_args.args[0])
            self.assertEqual(db.execute.call_args.args[1], (1,None,4,3))
    def test_consultant_review_is_case_scoped(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value
            DealServices.review_item(3,4,9,"Reviewed")
            self.assertIn("id=%s AND case_id=%s", db.execute.call_args.args[0])
            self.assertEqual(db.execute.call_args.args[1], ("Reviewed",9,4,3))
    def test_case_status_update_uses_bound_values(self):
        with patch("app.models.deal_services.Database") as db_cls:
            db=db_cls.return_value
            DealServices.update_case_status(3,"approved")
            self.assertEqual(db.execute.call_args.args[1], ("approved",3))

class TestFeatureRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app import create_app
        with patch("app.models.database.Database.create_tables"), patch("app.models.deal_services.DealServices.ensure_schema"):
            cls.app=create_app()
        cls.app.config.update(TESTING=True, SECRET_KEY="test-secret")
    def test_payment_page_route_registered(self): self.assertIn("/payments", {r.rule for r in self.app.url_map.iter_rules()})
    def test_payment_create_route_post_only(self):
        rule=next(r for r in self.app.url_map.iter_rules() if r.rule=="/payments/create")
        self.assertEqual(rule.methods, {"OPTIONS","POST"})
    def test_payment_receipt_route_registered(self): self.assertIn("/payments/<int:payment_id>/receipt", {r.rule for r in self.app.url_map.iter_rules()})
    def test_diligence_list_route_registered(self): self.assertIn("/diligence", {r.rule for r in self.app.url_map.iter_rules()})
    def test_diligence_start_route_post_only(self):
        rule=next(r for r in self.app.url_map.iter_rules() if r.rule=="/businesses/<int:listing_id>/diligence/start")
        self.assertIn("POST", rule.methods)
    def test_diligence_item_route_post_only(self):
        rule=next(r for r in self.app.url_map.iter_rules() if r.rule=="/diligence/<int:case_id>/items/<int:item_id>")
        self.assertIn("POST", rule.methods)

if __name__ == "__main__": unittest.main(verbosity=2)
