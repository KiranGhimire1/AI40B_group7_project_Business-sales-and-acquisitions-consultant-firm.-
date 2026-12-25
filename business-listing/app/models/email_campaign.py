
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator


class EmailCampaign(BaseModel):
    """One email sent to customers, and how many arrived, were opened and were clicked."""

    TABLE = "email_campaigns"
    COUNTS = ("sent", "delivered", "opened", "clicked")

    def __init__(
        self,
        record_id=None,
        subject="",
        sent_on=None,
        sent=0,
        delivered=0,
        opened=0,
        clicked=0,
    ):
        super().__init__(record_id)
        self._subject = subject
        self._sent_on = sent_on
        self._sent = sent
        self._delivered = delivered
        self._opened = opened
        self._clicked = clicked

    def to_dict(self):
        return {
            "id": self._id,
            "subject": self._subject,
            "sent_on": self._sent_on.isoformat(),
            "sent": self._sent,
            "delivered": self._delivered,
            "opened": self._opened,
            "clicked": self._clicked,
        }

    @classmethod
    def from_row(cls, row):
        return cls(
            row["id"],
            row["subject"],
            row["sent_on"],
            *(int(row[column]) for column in cls.COUNTS),
        )

    @classmethod
    def totals(cls, business_id, start, end):
        row = cls._db().fetch_one(
            "SELECT COUNT(*) AS campaigns, SUM(sent) AS sent, "
            "SUM(delivered) AS delivered, SUM(opened) AS opened, "
            "SUM(clicked) AS clicked FROM email_campaigns "
            "WHERE business_id = %s AND sent_on BETWEEN %s AND %s",
            (business_id, start, end),
        )
        return {key: int(value or 0) for key, value in row.items()}

    @classmethod
    def add(cls, business_id, data):
        errors = Validator.email_campaign(data)

        if errors:
            raise ValueError(f"Invalid email campaign data: {errors}")

        cls._db().execute(
            "INSERT INTO email_campaigns "
            "(business_id, subject, sent_on, sent, delivered, opened, clicked) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                business_id,
                str(data["subject"]).strip(),
                data["sent_on"],
                *(
                    Validator.to_number(data[column], whole=True)
                    for column in cls.COUNTS
                ),
            ),
        )
