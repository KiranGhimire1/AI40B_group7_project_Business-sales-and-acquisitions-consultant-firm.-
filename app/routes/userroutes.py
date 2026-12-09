from flask import Blueprint
from app.controllers.usercontroller import UserController

class UserRoutes:
    def __init__(self):
        """ Create the blueprint and controllers objects."""
        self.bp=Blueprint('user',__name__)
        self.controller=UserController()

    def registerBlueprint(self):
        """
        Connect URLs to controller methods"""

        self.bp.route('/')(self.controller.home)
        self.bp.route('/about')(self.controller.about)
        self.bp.route('/contact', methods=['GET', 'POST'])(self.controller.contact)
        self.bp.route('/createusers')(self.controller.createUser)
        # self.bp.route('/login')(self.controller.LoginUser)

        return self.bp
