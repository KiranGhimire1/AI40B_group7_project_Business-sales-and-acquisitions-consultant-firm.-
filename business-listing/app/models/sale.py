from app.models.base_model import BaseModel
from app.models.utils.validators import Validator


class Sale(BaseModel):
    """One sale: which product, through which channel, and how it was paid."""

    TABLE = "sales"
    CHANNELS = {"store": "Physical store", "website": "Website", "email": "Email",
                "facebook": "Facebook ads", "google": "Google ads", "tiktok": "TikTok ads"}
    AD_CHANNELS = ("facebook", "google", "tiktok")
    PAYMENTS = {"cash": "Cash", "esewa": "eSewa", "khalti": "Khalti", "fonepay": "Fonepay QR",
                "card": "Card", "bank": "Bank transfer"}

    def __init__(self, record_id=None, product_id=None, sold_on=None, channel="store", payment_method="cash",
                 quantity=0, unit_price=0.0, unit_cost=0.0):
        super().__init__(record_id)
        self._product_id = product_id
        self._sold_on = sold_on
        self._channel = channel
        self._payment_method = payment_method
        self._quantity = quantity
        self._unit_price = unit_price
        self._unit_cost = unit_cost

    @property
    def revenue(self):
        return self._quantity * self._unit_price

    def to_dict(self):
        return {"id": self._id, "product_id": self._product_id, "sold_on": self._sold_on.isoformat(),
                "channel": self._channel, "payment_method": self._payment_method,
                "quantity": self._quantity, "revenue": self.revenue}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["product_id"], row["sold_on"], row["channel"], row["payment_method"],
                   int(row["quantity"]), cls._num(row["unit_price"]), cls._num(row["unit_cost"]))

    # ---------- totals ----------
    SUMS = ("SUM(quantity) AS units, SUM(quantity * unit_price) AS revenue, "
            "SUM(quantity * (unit_price - unit_cost)) AS profit")

    @classmethod
    def _totals(cls, rows):
        return [{**row, "units": int(row["units"]), "revenue": cls._num(row["revenue"]),
                 "profit": cls._num(row["profit"])} for row in rows]

    @classmethod
    def last_day(cls, business_id):
        return cls._db().fetch_value("SELECT MAX(sold_on) FROM sales WHERE business_id = %s", (business_id,))

    @classmethod
    def grouped(cls, business_id, start, end):
        """Totals for each mix of product, channel and payment method. Every other total is added up from these."""
        return cls._totals(cls._db().fetch_all(
            f"SELECT product_id, channel, payment_method, {cls.SUMS} FROM sales "
            "WHERE business_id = %s AND sold_on BETWEEN %s AND %s "
            "GROUP BY product_id, channel, payment_method", (business_id, start, end)))

    @classmethod
    def daily(cls, business_id, start, end, channels=None, payment=None, product_ids=None):
        """Totals for each day with sales, for everything or only some channels, a payment method or products."""
        where, values = "business_id = %s AND sold_on BETWEEN %s AND %s", [business_id, start, end]
        for column, wanted in (("channel", channels), ("payment_method", payment and (payment,)),
                               ("product_id", product_ids)):
            if wanted:
                where += f" AND {column} IN ({', '.join(['%s'] * len(wanted))})"
                values += wanted
        return cls._totals(cls._db().fetch_all(
            f"SELECT sold_on, {cls.SUMS} FROM sales WHERE {where} GROUP BY sold_on ORDER BY sold_on", tuple(values)))

    @classmethod
    def weekly_units(cls, business_id, end, weeks):
        """{product id: units sold in each of the last weeks, oldest first}."""
        rows = cls._db().fetch_all(
            "SELECT product_id, FLOOR(DATEDIFF(%s, sold_on) / 7) AS weeks_ago, SUM(quantity) AS units FROM sales "
            "WHERE business_id = %s AND sold_on BETWEEN %s - INTERVAL %s DAY AND %s "
            "GROUP BY product_id, weeks_ago", (end, business_id, end, weeks * 7 - 1, end))
        history = {}
        for row in rows:
            history.setdefault(row["product_id"], [0] * weeks)[weeks - 1 - int(row["weeks_ago"])] = int(row["units"])
        return history

    @classmethod
    def weekly_ad_profit(cls, business_id, start, end):
        """{(platform, weeks before the end): profit from sales that came from that platform's adverts}."""
        rows = cls._db().fetch_all(
            f"SELECT channel, FLOOR(DATEDIFF(%s, sold_on) / 7) AS weeks_ago, {cls.SUMS} FROM sales "
            "WHERE business_id = %s AND sold_on BETWEEN %s AND %s AND channel IN ('facebook', 'google', 'tiktok') "
            "GROUP BY channel, weeks_ago", (end, business_id, start, end))
        return {(row["channel"], int(row["weeks_ago"])): row["profit"] for row in cls._totals(rows)}

    # ---------- saving ----------
    @classmethod
    def record(cls, business_id, data):
        """Saves a sale and takes it out of stock, both or neither.
        Returns the units in stock when there are too few, None when it worked."""
        product_id = Validator.to_number(data["product_id"], whole=True)
        quantity = Validator.to_number(data["quantity"], whole=True)
        if quantity is None or quantity <= 0:
            raise ValueError("Sale quantity must be a positive whole number.")
        with cls._db().transaction() as cursor:
            cursor.execute("SELECT unit_price, unit_cost, stock FROM products "
                           "WHERE id = %s AND business_id = %s FOR UPDATE", (product_id, business_id))
            product = cursor.fetchone()
            if product is None or product["stock"] < quantity:
                return product["stock"] if product else 0
            cursor.execute("UPDATE products SET stock = stock - %s WHERE id = %s", (quantity, product_id))
            cursor.execute(
                "INSERT INTO sales (business_id, product_id, sold_on, channel, payment_method, quantity, "
                "unit_price, unit_cost) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (business_id, product_id, data["sold_on"], data["channel"], data["payment_method"], quantity,
                 product["unit_price"], product["unit_cost"]))
        return None
