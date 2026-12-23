"""
============================================================
  OOP Concept: ENCAPSULATION (Route Registration)
============================================================
  - UserRoutes bundles the public pages together.
============================================================
"""

from flask import Blueprint
from app.controllers.user_controller import UserController


class UserRoutes:
    """Registers the public pages: home, about, contact and help."""

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("user", __name__)
        self.controller = UserController()

    def register(self):
        """
        Connect URLs to controller methods.
        Returns the blueprint for Flask to use.
        """
        self.bp.route("/")(self.controller.home)
        self.bp.route("/about")(self.controller.about)
        self.bp.route("/contact", methods=["GET", "POST"])(self.controller.contact)
        self.bp.route("/help")(self.controller.help)

        return self.bp
