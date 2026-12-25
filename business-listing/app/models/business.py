
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator


class Business(BaseModel):
    """The signed-in owner's own company. Feeds the valuation dashboard. One per user."""

    TABLE = "businesses"

    def __init__(self, record_id=None, owner_id=None, name="", category_id=None, location="",
                 founded_year=None, category_name="", default_multiple=3.0):
        super().__init__(record_id)
        self._owner_id = owner_id
        self._name = name
        self._category_id = category_id
        self._location = location
        self._founded_year = founded_year
        self._category_name = category_name
        self._default_multiple = default_multiple

    owner_id = property(lambda self: self._owner_id)
    name = property(lambda self: self._name)
    category_id = property(lambda self: self._category_id)
    location = property(lambda self: self._location)
    founded_year = property(lambda self: self._founded_year)
    category_name = property(lambda self: self._category_name)
    default_multiple = property(lambda self: self._default_multiple)

    def to_dict(self):
        return {
            "id": self._id,
            "name": self._name,
            "category_id": self._category_id,
            "category": self._category_name,
            "location": self._location,
            "founded_year": self._founded_year,
        }

    @classmethod
    def from_row(cls, row):
        return cls(
            row["id"],
            row["owner_id"],
            row["name"],
            row["category_id"],
            row["location"],
            row["founded_year"],
            row.get("category_name", ""),
            cls._num(row.get("default_multiple"), 3.0),
        )

    @classmethod
    def for_owner(cls, owner_id):
        row = cls._db().fetch_one(
            "SELECT b.*, c.name AS category_name, c.default_multiple "
            "FROM businesses b JOIN categories c ON c.id = b.category_id "
            "WHERE b.owner_id = %s",
            (owner_id,),
        )
        return cls.from_row(row) if row else None

    @classmethod
    def save_for_owner(cls, owner_id, data, valid_category_ids=None):
        """Insert or update an owner's business after validating its details."""
        if valid_category_ids is None:
            from app.models.category import Category
            valid_category_ids = Category.ids()

        errors = Validator.business(data, valid_category_ids)
        if errors:
            raise ValueError(f"Invalid business data: {errors}")

        cls._db().execute(
            "INSERT INTO businesses (owner_id, name, category_id, location, founded_year) "
            "VALUES (%s, %s, %s, %s, %s) AS new "
            "ON DUPLICATE KEY UPDATE name = new.name, category_id = new.category_id, "
            "location = new.location, founded_year = new.founded_year",
            (
                owner_id,
                str(data["name"]).strip(),
                int(data["category_id"]),
                str(data["location"]).strip(),
                Validator.to_number(data["founded_year"], whole=True),
            ),
        )
        return cls.for_owner(owner_id)
