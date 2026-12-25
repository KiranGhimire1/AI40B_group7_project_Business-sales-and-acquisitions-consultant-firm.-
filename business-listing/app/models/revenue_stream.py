
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator


class RevenueStream(BaseModel):
    """Where a business's revenue comes from (drives the Revenue Breakdown chart)."""

    TABLE = "revenue_streams"

    def __init__(self, record_id=None, business_id=None, label="", amount=0.0):
        super().__init__(record_id)
        self._business_id = business_id
        self._label = label
        self._amount = amount

    label = property(lambda self: self._label)
    amount = property(lambda self: self._amount)

    def to_dict(self):
        return {
            "id": self._id,
            "label": self._label,
            "amount": self._amount,
        }

    @classmethod
    def from_row(cls, row):
        return cls(
            row["id"],
            row["business_id"],
            row["label"],
            cls._num(row["amount"]),
        )

    @classmethod
    def for_business(cls, business_id):
        """Return revenue streams for a business, highest amount first."""
        rows = cls._db().fetch_all(
            "SELECT * FROM revenue_streams "
            "WHERE business_id = %s ORDER BY amount DESC",
            (business_id,),
        )
        return [cls.from_row(row) for row in rows]

    @classmethod
    def add(cls, business_id, data):
        """Validate and add a revenue stream."""
        errors = Validator.revenue_stream(data)
        if errors:
            raise ValueError(f"Invalid revenue stream data: {errors}")

        label = str(data["label"]).strip()
        amount = Validator.to_number(data["amount"])

        cls._db().execute(
            "INSERT INTO revenue_streams (business_id, label, amount) "
            "VALUES (%s, %s, %s)",
            (business_id, label, amount),
        )

    @classmethod
    def remove(cls, business_id, stream_id):
        """Delete a stream only when it belongs to the specified business."""
        _, count = cls._db().execute(
            "DELETE FROM revenue_streams "
            "WHERE id = %s AND business_id = %s",
            (stream_id, business_id),
        )
        return count > 0
