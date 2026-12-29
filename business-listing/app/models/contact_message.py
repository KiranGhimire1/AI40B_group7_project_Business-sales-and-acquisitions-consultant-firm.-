
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator
from app.models.base_model import BaseModel


class ContactMessage(BaseModel):
    """A message sent from the public "Contact Us" form."""

    TABLE = "contact_messages"

    def __init__(self, record_id=None, name="", email="", message="", created_at=None):
        super().__init__(record_id)
        self._name = name
        self._email = email
        self._message = message
        self._created_at = created_at

    name = property(lambda self: self._name)
    email = property(lambda self: self._email)
    message = property(lambda self: self._message)
    created_at = property(lambda self: self._created_at)

    def to_dict(self):
        return {
            "id": self._id,
            "name": self._name,
            "email": self._email,
            "message": self._message,
        }

    @classmethod
    def from_row(cls, row):
        return cls(
            row["id"],
            row["name"],
            row["email"],
            row["message"],
            row["created_at"],
        )

    @classmethod
    def latest(cls, limit):
        rows = cls._db().fetch_all("SELECT * FROM contact_messages ORDER BY id DESC LIMIT %s", (limit,))
        return [cls.from_row(row) for row in rows]

    @classmethod
    def create(cls, name, email, message):
        data = {
            "name": name,
            "email": email,
            "message": message,
        }

        errors = Validator.contact(data)

        if errors:
            raise ValueError(f"Invalid contact message data: {errors}")

        new_id, _ = cls._db().execute(
            "INSERT INTO contact_messages (name, email, message) "
            "VALUES (%s, %s, %s)",
            (
                name.strip(),
                email.strip().lower(),
                message.strip(),
            ),
        )
        return new_id
