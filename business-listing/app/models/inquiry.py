
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator
from app.models.base_model import BaseModel


class Inquiry(BaseModel):
    """A buyer's message to the seller of a listing ("Connect" step)."""

    TABLE = "inquiries"

    def __init__(
        self,
        record_id=None,
        listing_id=None,
        sender_id=None,
        message="",
        status="new",
        created_at=None,
        listing_title="",
        sender_name="",
        sender_email="",
        seller_name="",
    ):
        super().__init__(record_id)
        self._listing_id = listing_id
        self._sender_id = sender_id
        self._message = message
        self._status = status
        self._created_at = created_at
        self._listing_title = listing_title
        self._sender_name = sender_name
        self._sender_email = sender_email
        self._seller_name = seller_name

    listing_id = property(lambda self: self._listing_id)
    message = property(lambda self: self._message)
    status = property(lambda self: self._status)
    created_at = property(lambda self: self._created_at)
    listing_title = property(lambda self: self._listing_title)
    sender_name = property(lambda self: self._sender_name)
    sender_email = property(lambda self: self._sender_email)
    seller_name = property(lambda self: self._seller_name)

    def to_dict(self):
        return {
            "id": self._id,
            "listing_id": self._listing_id,
            "message": self._message,
            "status": self._status,
            "listing_title": self._listing_title,
            "sender_name": self._sender_name,
            "at": self._created_at.isoformat(),
        }

    @classmethod
    def from_row(cls, row):
        return cls(
            row["id"],
            row["listing_id"],
            row["sender_id"],
            row["message"],
            row["status"],
            row["created_at"],
            row.get("listing_title", ""),
            row.get("sender_name", ""),
            row.get("sender_email", ""),
            row.get("seller_name", ""),
        )

    @classmethod
    def create(cls, listing_id, sender_id, message):
        data = {"message": message}
        errors = Validator.inquiry(data)

        if errors:
            raise ValueError(f"Invalid inquiry data: {errors}")

        new_id, _ = cls._db().execute(
            "INSERT INTO inquiries (listing_id, sender_id, message) "
            "VALUES (%s, %s, %s)",
            (listing_id, sender_id, message.strip()),
        )
        return new_id

    @classmethod
    def received_by(cls, seller_id):
        rows = cls._db().fetch_all(
            "SELECT i.*, l.title AS listing_title, "
            "u.full_name AS sender_name, u.email AS sender_email "
            "FROM inquiries i "
            "JOIN listings l ON l.id = i.listing_id "
            "JOIN users u ON u.id = i.sender_id "
            "WHERE l.seller_id = %s "
            "ORDER BY i.created_at DESC, i.id DESC",
            (seller_id,),
        )
        return [cls.from_row(row) for row in rows]

    @classmethod
    def sent_by(cls, sender_id):
        rows = cls._db().fetch_all(
            "SELECT i.*, l.title AS listing_title, "
            "s.full_name AS seller_name "
            "FROM inquiries i "
            "JOIN listings l ON l.id = i.listing_id "
            "JOIN users s ON s.id = l.seller_id "
            "WHERE i.sender_id = %s "
            "ORDER BY i.created_at DESC, i.id DESC",
            (sender_id,),
        )
        return [cls.from_row(row) for row in rows]

    @classmethod
    def unread_count(cls, seller_id):
        return cls._db().fetch_value(
            "SELECT COUNT(*) FROM inquiries i "
            "JOIN listings l ON l.id = i.listing_id "
            "WHERE l.seller_id = %s AND i.status = 'new'",
            (seller_id,),
            0,
        )

    @classmethod
    def mark_all_read(cls, seller_id):
        cls._db().execute(
            "UPDATE inquiries i JOIN listings l ON l.id = i.listing_id "
            "SET i.status = 'read' "
            "WHERE l.seller_id = %s AND i.status = 'new'",
            (seller_id,),
        )
