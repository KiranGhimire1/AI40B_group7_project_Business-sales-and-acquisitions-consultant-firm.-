"""
============================================================
  OOP Concept: ENCAPSULATION (Route Registration)
============================================================
  - DueDiligenceRoutes bundles the Due Diligence routes.
  - Every page needs a login: login_required (app/auth.py)
    wraps each controller method before it is registered.
============================================================
"""

from flask import Blueprint
from app.auth import login_required
from app.controllers.due_diligence_controller import DueDiligenceController


class DueDiligenceRoutes:
    """Registers the Due Diligence Checklist URLs."""

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("diligence", __name__)
        self.controller = DueDiligenceController()

    def register(self):
        """
        Connect URLs to controller methods.
        Returns the blueprint for Flask to use.
        """
        c = self.controller
        self.bp.route("/due-diligence")(login_required(c.index))
        self.bp.route("/due-diligence/start/<int:listing_id>", methods=["POST"])(login_required(c.start))
        self.bp.route("/due-diligence/<int:checklist_id>")(login_required(c.view))
        self.bp.route("/due-diligence/<int:checklist_id>/delete", methods=["POST"])(login_required(c.delete_checklist))
        self.bp.route("/due-diligence/<int:checklist_id>/items/add", methods=["POST"])(login_required(c.add_item))
        self.bp.route("/due-diligence/item/<int:item_id>/status", methods=["POST"])(login_required(c.update_status))
        self.bp.route("/due-diligence/item/<int:item_id>/edit", methods=["POST"])(login_required(c.edit_item))
        self.bp.route("/due-diligence/item/<int:item_id>/delete", methods=["POST"])(login_required(c.delete_item))

        return self.bp
