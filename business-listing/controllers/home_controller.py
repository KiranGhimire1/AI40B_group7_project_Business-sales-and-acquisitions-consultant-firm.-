from flask import current_app

from controllers.base_controller import BaseController
from models import Category, ContactMessage, Listing
from services import LandingContent
from utils.formatting import Rupees
from utils.validators import Validator


class HomeController(BaseController):
    """Public pages: the landing page, About Us and the Contact Us form."""

    NAME = "home"

    def _register_routes(self):
        self._route("/", "index", self.index)
        self._route("/about", "about", self.about)
        self._route("/contact", "contact", self.contact, ("POST",))

    def index(self):
        content = LandingContent(current_app.static_folder, current_app.config["PLAN_PRICES"])
        return self._render("landing.html", content=content, rupees=Rupees.full)

    def about(self):
        featured, _ = Listing.search(sort="popular", per_page=3)
        return self._render("home.html", stats=Listing.marketplace_stats(),
                            featured=featured, categories=Category.all())

    def contact(self):
        self._verify_csrf()
        data = self._input()
        errors = Validator.contact(data)
        if errors:
            return self._fail(errors)
        ContactMessage.create(data["name"], data["email"], data["message"])
        return self._ok(message="Thanks! We will get back to you within one business day.")
