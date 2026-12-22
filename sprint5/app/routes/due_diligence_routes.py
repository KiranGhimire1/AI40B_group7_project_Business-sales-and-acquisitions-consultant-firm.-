
"""
============================================================
  OOP Concept: ENCAPSULATION (Route Registration)
============================================================
  - DueDiligenceRoutes bundles the Due Diligence routes.
  - Authentication and authorization are handled by
    DueDiligenceController through BaseController.
============================================================
"""

from flask import Blueprint
from app.controllers.due_diligence_controller import DueDiligenceController


class DueDiligenceRoutes:
    """Registers the Due Diligence Checklist URLs."""

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("diligence", __name__)
        self.controller = DueDiligenceController()

    def register(self):
        """Connect URLs to controller methods."""
        c = self.controller

        self.bp.route("/due-diligence")(c.index)
        self.bp.route(
            "/due-diligence/start/<int:listing_id>",
            methods=["POST"]
        )(c.start)
        self.bp.route("/due-diligence/<int:checklist_id>")(c.view)
        self.bp.route(
            "/due-diligence/<int:checklist_id>/delete",
            methods=["POST"]
        )(c.delete_checklist)
        self.bp.route(
            "/due-diligence/<int:checklist_id>/items/add",
            methods=["POST"]
        )(c.add_item)
        self.bp.route(
            "/due-diligence/item/<int:item_id>/status",
            methods=["POST"]
        )(c.update_status)
        self.bp.route(
            "/due-diligence/item/<int:item_id>/edit",
            methods=["POST"]
        )(c.edit_item)
        self.bp.route(
            "/due-diligence/item/<int:item_id>/delete",
            methods=["POST"]
        )(c.delete_item)

        return self.bp
