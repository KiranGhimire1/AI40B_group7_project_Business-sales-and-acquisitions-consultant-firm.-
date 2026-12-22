from flask import current_app

from controllers.base_controller import BaseController
from models import Category, ContactMessage, Listing
from services import LandingContent, RateLimiter
from utils.formatting import Money
from utils.validators import Validator


class HomeController(BaseController):
    """Public pages: the landing page, About Us and the Contact Us form."""

    NAME = "home"

    def __init__(self):
        self.__contact_limiter = RateLimiter(5, 10 * 60)
        super().__init__()

    def _register_routes(self):
        self._route("/", "index", self.index)
        self._route("/about", "about", self.about)
        self._route("/contact", "contact", self.contact, ("POST",))

    def index(self):
        content = LandingContent(current_app.static_folder, current_app.config["PLAN_PRICES"])
        return self._render("landing.html", content=content, rupees=Money.full)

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
        address = self._client_ip()
        if self.__contact_limiter.is_blocked(address):
            return self._fail(message="You have sent several messages. Please try again later.", status=429)
        self.__contact_limiter.record(address)
        ContactMessage.create(data["name"], data["email"], data["message"])
        return self._ok(message="Thanks! We will get back to you within one business day.")
