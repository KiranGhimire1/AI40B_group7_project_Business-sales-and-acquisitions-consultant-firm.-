from flask import Blueprint
from app.controllers.browsecontroller import BrowseController

class BrowseRoutes:
    def __init__(self):
        """ Create the blueprint and controllers objects."""
        self.bp=Blueprint('browse',__name__)
        self.controller=BrowseController()

    def registerBlueprint(self):
        """
        Connect URLs to controller methods"""

        self.bp.route('/businesses')(self.controller.browse)
        self.bp.route('/businesses/results')(self.controller.results)
        self.bp.route('/businesses/<int:listing_id>')(self.controller.detail)

        return self.bp
