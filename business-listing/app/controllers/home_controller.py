from flask import current_app

from app.controllers.base_controller import BaseController
from app.models import Category, ContactMessage, Listing
from app.models.services import LandingContent, RateLimiter
from app.models.utils.formatting import Money
from app.models.utils.validators import Validator


class HomeController(BaseController):
    """Public pages: the landing page, About Us and the Contact Us form."""

    def __init__(self):
        self.__contact_limiter = RateLimiter(5, 10 * 60)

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
