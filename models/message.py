from models.base_model import BaseModel


class Message(BaseModel):
    """One chat message inside a deal."""

    TABLE = "messages"

    def __init__(self, record_id=None, deal_id=None, sender_id=None, body="", created_at=None):
        super().__init__(record_id)
        self._deal_id = deal_id
        self._sender_id = sender_id
        self._body = body
        self._created_at = created_at

    sender_id = property(lambda self: self._sender_id)
    body = property(lambda self: self._body)
    created_at = property(lambda self: self._created_at)

    def to_dict(self):
        return {"id": self._id, "body": self._body, "at": self._created_at.isoformat()}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["deal_id"], row["sender_id"], row["body"], row["created_at"])

    @classmethod
    def send(cls, deal_id, sender_id, body):
        cls._db().execute("INSERT INTO messages (deal_id, sender_id, body) VALUES (%s, %s, %s)",
                          (deal_id, sender_id, body))
        cls._db().execute("UPDATE deals SET updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                          (deal_id,))

    @classmethod
    def thread(cls, deal_id, reader_id):
        """Latest 200 messages, oldest first. Marks the other person's messages as read."""
        cls._db().execute("UPDATE messages SET is_read = 1 WHERE deal_id = %s AND sender_id <> %s",
                          (deal_id, reader_id))
        rows = cls._db().fetch_all(
            "SELECT * FROM messages WHERE deal_id = %s ORDER BY id DESC LIMIT 200", (deal_id,))
        return [cls.from_row(r) for r in reversed(rows)]

    @classmethod
    def unread_count(cls, user_id):
        row = cls._db().fetch_one(
            "SELECT COUNT(*) AS total FROM messages m JOIN deals d ON d.id = m.deal_id "
            "JOIN businesses b ON b.id = d.business_id "
            "WHERE m.is_read = 0 AND m.sender_id <> %s AND (d.buyer_id = %s OR b.seller_id = %s)",
            (user_id, user_id, user_id))
        return row["total"]
