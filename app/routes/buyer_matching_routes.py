"""
============================================================
  OOP Concept: ENCAPSULATION (Route Registration)
============================================================
  - BuyerMatchingRoutes bundles the Buyer Matching routes.
============================================================
"""

from flask import Blueprint
from app.controllers.buyer_matching_controller import BuyerMatchingController


class BuyerMatchingRoutes:
    """Registers the Buyer Matching URLs."""

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("matching", __name__)
        self.controller = BuyerMatchingController()

    def register(self):
        """
        Connect URLs to controller methods.
        Returns the blueprint for Flask to use.
        """
        self.bp.route("/matching")(self.controller.matches)
        self.bp.route("/matching/preferences", methods=["POST"])(self.controller.save_preferences)
        self.bp.route("/matching/preferences/clear", methods=["POST"])(self.controller.clear_preferences)

        return self.bp
