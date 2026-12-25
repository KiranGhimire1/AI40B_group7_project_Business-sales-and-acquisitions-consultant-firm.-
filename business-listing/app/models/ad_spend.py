
"""Model for daily advertising expenditure."""

from app.models.base_model import BaseModel
from app.models.sale import Sale
from app.models.utils.validators import Validator


class AdSpend(BaseModel):
    """Money spent on adverts on one platform on one day."""

    TABLE = "ad_spend"

    def __init__(
        self,
        record_id=None,
        platform="",
        spent_on=None,
        amount=0.0,
        clicks=0,
    ):
        super().__init__(record_id)
        self._platform = platform
        self._spent_on = spent_on
        self._amount = amount
        self._clicks = clicks

    def to_dict(self):
        return {
            "id": self._id,
            "platform": self._platform,
            "spent_on": self._spent_on.isoformat(),
            "amount": self._amount,
            "clicks": self._clicks,
        }

    @classmethod
    def from_row(cls, row):
        return cls(
            row["id"],
            row["platform"],
            row["spent_on"],
            cls._num(row["amount"]),
            int(row["clicks"]),
        )

    @classmethod
    def weekly(cls, business_id, start, end):
        """Return weekly advertising spend and clicks per platform."""
        rows = cls._db().fetch_all(
            "SELECT platform, FLOOR(DATEDIFF(%s, spent_on) / 7) AS weeks_ago, "
            "SUM(amount) AS spend, SUM(clicks) AS clicks "
            "FROM ad_spend WHERE business_id = %s "
            "AND spent_on BETWEEN %s AND %s "
            "GROUP BY platform, weeks_ago",
            (end, business_id, start, end),
        )

        return [
            {
                "platform": row["platform"],
                "weeks_ago": int(row["weeks_ago"]),
                "spend": cls._num(row["spend"]),
                "clicks": int(row["clicks"]),
            }
            for row in rows
        ]

    @classmethod
    def add(cls, business_id, data):
        """Validate advertising data before inserting it into MySQL."""
        errors = Validator.ad_spend(data, Sale.AD_CHANNELS)

        if errors:
            raise ValueError(f"Invalid advertising data: {errors}")

        platform = str(data["platform"]).strip()
        amount = Validator.to_number(data["amount"])
        clicks = Validator.to_number(data["clicks"], whole=True)

        cls._db().execute(
            "INSERT INTO ad_spend (business_id, platform, spent_on, amount, clicks) VALUES (%s, %s, %s, %s, %s)",
            (
                business_id,
                platform,
                data["spent_on"],
                amount,
                clicks,
            ),
        )
