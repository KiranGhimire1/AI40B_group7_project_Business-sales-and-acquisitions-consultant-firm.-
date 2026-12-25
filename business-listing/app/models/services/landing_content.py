"""Content for the public landing page: plans, payment methods and sample listings."""
import os
from abc import ABC, abstractmethod

from app.models import Listing
from app.models.utils.formatting import Money


class Plan:
    """A subscription plan. monthly_price is None until the price has been decided."""

    def __init__(self, key, name, audience, features, monthly_price=None, highlighted=False):
        self._key = key
        self._name = name
        self._audience = audience
        self._features = tuple(features)
        self._monthly_price = monthly_price
        self._highlighted = highlighted

    key = property(lambda self: self._key)
    name = property(lambda self: self._name)
    audience = property(lambda self: self._audience)
    features = property(lambda self: self._features)
    monthly_price = property(lambda self: self._monthly_price)
    highlighted = property(lambda self: self._highlighted)

    @property
    def price_label(self):
        if self._monthly_price is None:
            return "Price at launch"
        return f"{Money.full(self._monthly_price)} a month"


class PaymentMethod(ABC):
    """Parent of every way to pay. Each child explains its own steps (abstraction)."""

    icon = "cash"  # line icon, used when there is no brand logo

    def __init__(self, key, name, logo=None):
        self._key = key
        self._name = name
        self._logo = logo

    key = property(lambda self: self._key)
    name = property(lambda self: self._name)

    @property
    def logo(self):
        """Path of the brand's own logo inside static/, or None."""
        return f"images/payments/{self._logo}" if self._logo else None

    @abstractmethod
    def instructions(self):
        """One sentence telling the customer what happens when they pay this way."""


class WalletPayment(PaymentMethod):
    """eSewa, Khalti: the customer approves the payment inside the wallet."""

    def instructions(self):
        return f"You approve the payment in your {self._name} account, then come straight back."


class QrPayment(PaymentMethod):
    """Fonepay: the customer scans a QR code."""

    icon = "qr"

    def instructions(self):
        return "Scan one QR code with your mobile banking app."


class BankTransfer(PaymentMethod):
    """A manual transfer, checked by a person."""

    icon = "bank"

    def instructions(self):
        return "Transfer to our account and send the receipt. We switch your plan on once it arrives."


class LandingContent:
    """Everything the landing page template needs, gathered in one object."""

    PHOTO_FOLDER = os.path.join("images", "landing")
    PHOTO_NAMES = ("notebook", "shop", "restaurant", "factory")

    def __init__(self, static_folder, plan_prices=None):
        self.__static_folder = static_folder
        self.__plan_prices = plan_prices or {}

    @property
    def plans(self):
        price = self.__plan_prices.get
        return [
            Plan("starter", "Starter", "One shop or café",
                 ("1 branch", "Sales, stock and customer credit", "Daily summary on your phone"),
                 price("starter")),
            Plan("growth", "Growth", "Several branches and online sales",
                 ("Up to 5 branches", "Profit, VAT estimate and ad results",
                  "A business listing when you want one"),
                 price("growth"), highlighted=True),
            Plan("enterprise", "Enterprise", "Wholesalers and factories",
                 ("Unlimited branches and warehouses", "Production cost per piece",
                  "Help moving your old records"),
                 price("enterprise")),
        ]

    @property
    def payment_methods(self):
        """Different classes, used the same way by the template (polymorphism)."""
        return [WalletPayment("esewa", "eSewa", "esewa.svg"),
                WalletPayment("khalti", "Khalti", "khalti.png"),
                QrPayment("fonepay", "Fonepay QR", "fonepay.svg"),
                BankTransfer("bank", "Bank transfer")]

    @property
    def sample_listings(self):
        """Example businesses. They are never saved, so they have no id."""
        return [
            Listing(title="Lakeside café", location="Pokhara",
                    asking_price=18_500_000, annual_revenue=24_000_000, ebitda=3_800_000),
            Listing(title="Garment factory", location="Bhaktapur",
                    asking_price=32_000_000, annual_revenue=51_000_000, ebitda=7_200_000),
            Listing(title="Hill hotel", location="Bandipur",
                    asking_price=47_500_000, annual_revenue=36_000_000, ebitda=9_400_000),
        ]

    @property
    def photos(self):
        """{name: path inside static/} for the photos that have been added so far."""
        found = {}
        for name in self.PHOTO_NAMES:
            if os.path.exists(os.path.join(self.__static_folder, self.PHOTO_FOLDER, f"{name}.webp")):
                found[name] = f"images/landing/{name}.webp"
        return found
