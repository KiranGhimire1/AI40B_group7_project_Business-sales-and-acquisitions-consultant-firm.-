from app.models.base_model import BaseModel
from app.models.utils.validators import Validator


class Product(BaseModel):
    """Something the business sells, and how many are left."""

    TABLE = "products"

    def __init__(self, record_id=None, business_id=None, name="", unit_price=0.0, unit_cost=0.0,
                 stock=0, lead_days=14):
        super().__init__(record_id)
        self._business_id = business_id
        self._name = name
        self._unit_price = unit_price
        self._unit_cost = unit_cost
        self._stock = stock
        self._lead_days = lead_days

    name = property(lambda self: self._name)
    unit_price = property(lambda self: self._unit_price)
    unit_cost = property(lambda self: self._unit_cost)
    stock = property(lambda self: self._stock)
    lead_days = property(lambda self: self._lead_days)

    @property
    def unit_profit(self):
        return self._unit_price - self._unit_cost

    @property
    def stock_value(self):
        """What the stock on the shelf cost to buy."""
        return self._stock * self._unit_cost

    def to_dict(self):
        return {"id": self._id, "name": self._name, "unit_price": self._unit_price,
                "unit_cost": self._unit_cost, "stock": self._stock, "lead_days": self._lead_days}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["business_id"], row["name"], cls._num(row["unit_price"]),
                   cls._num(row["unit_cost"]), int(row["stock"]), int(row["lead_days"]))

    # ---------- queries ----------
    @classmethod
    def for_business(cls, business_id):
        rows = cls._db().fetch_all("SELECT * FROM products WHERE business_id = %s ORDER BY name", (business_id,))
        return [cls.from_row(r) for r in rows]

    @classmethod
    def save(cls, business_id, data):
        """Adds a product, or updates the one that already has this name."""
        errors = Validator.product(data)
        if errors:
            raise ValueError(f"Invalid product data: {errors}")

        number = Validator.to_number
        cls._db().execute(
            "INSERT INTO products (business_id, name, unit_price, unit_cost, stock, lead_days) "
            "VALUES (%s, %s, %s, %s, %s, %s) AS new "
            "ON DUPLICATE KEY UPDATE unit_price = new.unit_price, unit_cost = new.unit_cost, "
            "stock = new.stock, lead_days = new.lead_days",
            (business_id, str(data["name"]).strip(), number(data["unit_price"]), number(data["unit_cost"]),
             number(data["stock"], whole=True), number(data["lead_days"], whole=True)))

    @classmethod
    def restock(cls, business_id, product_id, quantity):
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Restock quantity must be a positive whole number.")

        _, count = cls._db().execute(
            "UPDATE products SET stock = stock + %s WHERE id = %s AND business_id = %s",
            (quantity, product_id, business_id))
        return count > 0
