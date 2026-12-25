
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator
from app.models.base_model import BaseModel


class StoreReview(BaseModel):
    """A customer's rating of the physical store, from 1 to 5."""

    TABLE = "store_reviews"

    def __init__(self, record_id=None, rating=5, comment="", reviewed_on=None):
        super().__init__(record_id)
        self._rating = rating
        self._comment = comment
        self._reviewed_on = reviewed_on

    rating = property(lambda self: self._rating)
    comment = property(lambda self: self._comment)
    reviewed_on = property(lambda self: self._reviewed_on)

    def to_dict(self):
        return {
            "id": self._id,
            "rating": self._rating,
            "comment": self._comment,
            "reviewed_on": self._reviewed_on.isoformat(),
        }

    @classmethod
    def from_row(cls, row):
        return cls(
            row["id"],
            int(row["rating"]),
            row["comment"] or "",
            row["reviewed_on"],
        )

    @classmethod
    def between(cls, business_id, start, end):
        rows = cls._db().fetch_all(
            "SELECT * FROM store_reviews WHERE business_id = %s "
            "AND reviewed_on BETWEEN %s AND %s "
            "ORDER BY reviewed_on DESC, id DESC",
            (business_id, start, end),
        )
        return [cls.from_row(row) for row in rows]

    @classmethod
    def add(cls, business_id, data):
        errors = Validator.store_review(data)

        if errors:
            raise ValueError(f"Invalid store review data: {errors}")

        cls._db().execute(
            "INSERT INTO store_reviews "
            "(business_id, rating, comment, reviewed_on) "
            "VALUES (%s, %s, %s, %s)",
            (
                business_id,
                Validator.to_number(data["rating"], whole=True),
                str(data.get("comment", "")).strip() or None,
                data["reviewed_on"],
            ),
        )
