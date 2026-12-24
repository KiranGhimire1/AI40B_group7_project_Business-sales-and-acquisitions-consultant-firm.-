from app.models.base_model import BaseModel
from app.models.utils.validators import Validator


class AdSpend(BaseModel):
    """Money spent on adverts on one platform on one day."""

    TABLE = "ad_spend"

    def __init__(self, record_id=None, platform="", spent_on=None, amount=0.0, clicks=0):
        super().__init__(record_id)
        self._platform = platform
        self._spent_on = spent_on
        self._amount = amount
        self._clicks = clicks

    def to_dict(self):
        return {"id": self._id, "platform": self._platform, "spent_on": self._spent_on.isoformat(),
                "amount": self._amount, "clicks": self._clicks}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["platform"], row["spent_on"], cls._num(row["amount"]), int(row["clicks"]))

    @classmethod
    def weekly(cls, business_id, start, end):
        """Spend and clicks for each platform and week. Weeks are counted back from the end."""
        rows = cls._db().fetch_all(
            "SELECT platform, FLOOR(DATEDIFF(%s, spent_on) / 7) AS weeks_ago, SUM(amount) AS spend, "
            "SUM(clicks) AS clicks FROM ad_spend WHERE business_id = %s AND spent_on BETWEEN %s AND %s "
            "GROUP BY platform, weeks_ago", (end, business_id, start, end))
        return [{"platform": r["platform"], "weeks_ago": int(r["weeks_ago"]), "spend": cls._num(r["spend"]),
                 "clicks": int(r["clicks"])} for r in rows]

    @classmethod
    def add(cls, business_id, data):
        cls._db().execute(
            "INSERT INTO ad_spend (business_id, platform, spent_on, amount, clicks) VALUES (%s, %s, %s, %s, %s)",
            (business_id, data["platform"], data["spent_on"], Validator.to_number(data["amount"]),
             Validator.to_number(data["clicks"], whole=True)))
