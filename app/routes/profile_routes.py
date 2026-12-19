"""
============================================================
  OOP Concept: ENCAPSULATION (Route Registration)
============================================================
  - ProfileRoutes bundles the Profile Management routes.
============================================================
"""

from flask import Blueprint
from app.controllers.profile_controller import ProfileController


class ProfileRoutes:
    """Registers the Profile Management URLs."""

    def __init__(self):
        """Create the blueprint and controller objects."""
        self.bp = Blueprint("profile", __name__)
        self.controller = ProfileController()

    def register(self):
        """
        Connect URLs to controller methods.
        Returns the blueprint for Flask to use.
        """
        self.bp.route("/profile")(self.controller.profile)
        self.bp.route("/profile/update", methods=["POST"])(self.controller.update_details)
        self.bp.route("/profile/photo", methods=["POST"])(self.controller.upload_photo)
        self.bp.route("/profile/photo/remove", methods=["POST"])(self.controller.remove_photo)
        self.bp.route("/profile/preferences", methods=["POST"])(self.controller.update_preferences)
        self.bp.route("/profile/password", methods=["POST"])(self.controller.change_password)
        self.bp.route("/profile/verify-email/<token>")(self.controller.verify_email)
        self.bp.route("/profile/email/resend", methods=["POST"])(self.controller.resend_verification)
        self.bp.route("/profile/email/cancel", methods=["POST"])(self.controller.cancel_email_change)

        return self.bp
