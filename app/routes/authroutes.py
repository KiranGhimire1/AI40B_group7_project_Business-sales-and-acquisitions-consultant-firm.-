from flask import Blueprint
from app.controllers.authcontroller import AuthController

class AuthRoutes:
    def __init__(self):
        """ Create the blueprint and controllers objects."""
        self.bp=Blueprint('auth',__name__)
        self.controller=AuthController()

    def registerBlueprint(self):
        """
        Connect URLs to controller methods"""

        self.bp.route('/login', methods=['GET', 'POST'])(self.controller.login)
        self.bp.route('/register', methods=['GET', 'POST'])(self.controller.register)
        self.bp.route('/logout', methods=['POST'])(self.controller.logout)
        self.bp.route('/logout/all', methods=['POST'])(self.controller.logout_all)

        return self.bp
