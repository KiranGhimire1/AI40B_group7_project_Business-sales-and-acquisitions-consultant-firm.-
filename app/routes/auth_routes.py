"""
============================================================
  OOP Concept: ENCAPSULATION (Route Registration)
============================================================
  - AuthRoutes is a class that bundles all auth-related
    routes together: this is Encapsulation.
  - The controller object is stored inside the class.
  - The register() method wires URLs to controller methods.
============================================================
"""

from flask import Blueprint
from app.controllers.auth_controller import AuthController


class AuthRoutes:
    """
    Registers all authentication-related URL routes.

    Encapsulation:
      - The blueprint and controller are bundled together
      - Outside code just calls AuthRoutes.register()
    """

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("auth", __name__)
        self.controller = AuthController()

    def register(self):
        """
        Connect URLs to controller methods.
        Returns the blueprint for Flask to use.
        """
        self.bp.route("/login", methods=["GET", "POST"])(self.controller.login)
        self.bp.route("/register", methods=["GET", "POST"])(self.controller.register)
        self.bp.route("/logout", methods=["POST"])(self.controller.logout)
        self.bp.route("/logout/all", methods=["POST"])(self.controller.logout_all)

        self.bp.route("/dashboard")(self.controller.dashboard)

        return self.bp
