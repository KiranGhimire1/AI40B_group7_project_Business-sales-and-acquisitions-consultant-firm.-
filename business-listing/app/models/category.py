from app.models.base_model import BaseModel


class Category(BaseModel):
    """An industry. default_multiple is the typical EBITDA multiple buyers pay in that industry."""

    TABLE = "categories"

    def __init__(self, record_id=None, name="", slug="", default_multiple=3.0, listing_count=0):
        super().__init__(record_id)
        self._name = name
        self._slug = slug
        self._default_multiple = default_multiple
        self._listing_count = listing_count

    @property
    def name(self):
        return self._name

    @property
    def slug(self):
        return self._slug

    @property
    def default_multiple(self):
        return self._default_multiple

    @property
    def listing_count(self):
        return self._listing_count

    def to_dict(self):
        return {"id": self._id, "name": self._name, "slug": self._slug,
                "default_multiple": self._default_multiple, "listing_count": self._listing_count}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["name"], row["slug"], cls._num(row["default_multiple"]),
                   int(row.get("listing_count") or 0))

    @classmethod
    def all(cls):
        """Every industry with how many active listings it has (LEFT JOIN + GROUP BY)."""
        rows = cls._db().fetch_all(
            "SELECT c.*, COUNT(l.id) AS listing_count "
            "FROM categories c LEFT JOIN listings l ON l.category_id = c.id AND l.status = 'active' AND l.verification = 'approved' "
            "GROUP BY c.id ORDER BY c.name"
        )
        return [cls.from_row(r) for r in rows]

    @classmethod
    def ids(cls):
        return {row["id"] for row in cls._db().fetch_all("SELECT id FROM categories")}
