from controllers.base_controller import BaseController
from models import Category, ContactMessage, Listing
from utils.validators import Validator


class HomeController(BaseController):
    """Public landing page and the Contact Us form."""

    NAME = "home"

    def _register_routes(self):
        self._route("/", "index", self.index)
        self._route("/contact", "contact", self.contact, ("POST",))

    def index(self):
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
