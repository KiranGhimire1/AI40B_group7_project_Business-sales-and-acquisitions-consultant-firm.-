import secrets

from models.base_model import BaseModel

CATEGORIES = ("Retail", "Food & Beverage", "Technology", "Services",
              "Manufacturing", "Hospitality", "Other")


class Business(BaseModel):
    """A business listed for sale."""

    TABLE = "businesses"
    SELECT = ("SELECT b.*, u.full_name AS seller_name FROM businesses b "
              "JOIN users u ON u.id = b.seller_id ")

    def __init__(self, record_id=None, seller_id=None, seller_name="", title="", category="",
                 location="", price=0, description="", status="active", share_token="",
                 created_at=None):
        super().__init__(record_id)
        self._seller_id = seller_id
        self._seller_name = seller_name
        self._title = title
        self._category = category
        self._location = location
        self._price = price
        self._description = description
        self._status = status
        self._share_token = share_token
        self._created_at = created_at

    seller_id = property(lambda self: self._seller_id)
    seller_name = property(lambda self: self._seller_name)
    title = property(lambda self: self._title)
    category = property(lambda self: self._category)
    location = property(lambda self: self._location)
    price = property(lambda self: self._price)
    description = property(lambda self: self._description)
    status = property(lambda self: self._status)
    share_token = property(lambda self: self._share_token)
    created_at = property(lambda self: self._created_at)

    @property
    def is_active(self):
        return self._status == "active"

    def to_dict(self):
        return {"id": self._id, "title": self._title, "category": self._category,
                "location": self._location, "price": float(self._price),
                "description": self._description, "status": self._status}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["seller_id"], row.get("seller_name", ""), row["title"],
                   row["category"], row["location"], row["price"], row["description"],
                   row["status"], row["share_token"], row["created_at"])

    @classmethod
    def find_by_id(cls, record_id):
        row = cls._db().fetch_one(cls.SELECT + "WHERE b.id = %s", (record_id,))
        return cls.from_row(row) if row else None

    @classmethod
    def find_by_token(cls, token):
        row = cls._db().fetch_one(cls.SELECT + "WHERE b.share_token = %s", (token,))
        return cls.from_row(row) if row else None

    @classmethod
    def create(cls, seller_id, data):
        new_id, _ = cls._db().execute(
            "INSERT INTO businesses (seller_id, title, category, location, price, "
            "description, share_token) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (seller_id, data["title"].strip(), data["category"], data["location"].strip(),
             data["price"].strip(), data["description"].strip(), secrets.token_urlsafe(16)),
        )
        return cls.find_by_id(new_id)

    @classmethod
    def search(cls, keyword="", category="", location="", min_price=None, max_price=None):
        """Active listings matching every filter given. Values are always parameters."""
        where, params = ["b.status = 'active'"], []
        if keyword:
            where.append("(b.title LIKE %s OR b.description LIKE %s)")
            params += [cls.__like(keyword)] * 2
        if category:
            where.append("b.category = %s")
            params.append(category)
        if location:
            where.append("b.location LIKE %s")
            params.append(cls.__like(location))
        if min_price is not None:
            where.append("b.price >= %s")
            params.append(min_price)
        if max_price is not None:
            where.append("b.price <= %s")
            params.append(max_price)
        rows = cls._db().fetch_all(
            cls.SELECT + "WHERE " + " AND ".join(where) +
            " ORDER BY b.created_at DESC, b.id DESC LIMIT 50", tuple(params))
        return [cls.from_row(r) for r in rows]

    @classmethod
    def listed_by(cls, seller_id):
        rows = cls._db().fetch_all(
            cls.SELECT + "WHERE b.seller_id = %s ORDER BY b.created_at DESC, b.id DESC",
            (seller_id,))
        return [cls.from_row(r) for r in rows]

    @staticmethod
    def __like(text):
        for char in ("\\", "%", "_"):
            text = text.replace(char, "\\" + char)
        return f"%{text}%"
