from flask import Blueprint
from app.controllers.accountcontroller import AccountController

class AccountRoutes:
    def __init__(self):
        """ Create the blueprint and controllers objects."""
        self.bp=Blueprint('account',__name__)
        self.controller=AccountController()

    def registerBlueprint(self):
        """
        Connect URLs to controller methods"""

        self.bp.route('/dashboard')(self.controller.dashboard)
        self.bp.route('/profile')(self.controller.profile)
        self.bp.route('/help')(self.controller.help)

        return self.bp
