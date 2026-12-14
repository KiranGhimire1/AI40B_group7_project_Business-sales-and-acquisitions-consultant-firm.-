"""
============================================================
  OOP Concept: ENCAPSULATION (Route Registration)
============================================================
  - BrowseRoutes bundles the Browse Business routes together.
============================================================
"""

from flask import Blueprint
from app.controllers.browse_controller import BrowseController


class BrowseRoutes:
    """Registers the Browse Business URLs."""

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("browse", __name__)
        self.controller = BrowseController()

    def register(self):
        """
        Connect URLs to controller methods.
        Returns the blueprint for Flask to use.
        """
        self.bp.route("/businesses")(self.controller.browse)
        self.bp.route("/businesses/results")(self.controller.results)
        self.bp.route("/businesses/<int:listing_id>")(self.controller.detail)

        return self.bp
