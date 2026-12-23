from models.base_model import BaseModel

STATUS_LABELS = {"interested": "Interested", "negotiating": "Negotiating",
                 "closed": "Closed", "declined": "Declined", "withdrawn": "Withdrawn"}
OPEN = ("interested", "negotiating")


class Deal(BaseModel):
    """One buyer's interest in one listing."""

    TABLE = "deals"
    SELECT = ("SELECT d.*, b.title, b.price, b.seller_id, s.full_name AS seller_name, "
              "u.full_name AS buyer_name, "
              "(SELECT COUNT(*) FROM messages m WHERE m.deal_id = d.id "
              " AND m.sender_id <> %s AND m.is_read = 0) AS unread, "
              "(SELECT m.body FROM messages m WHERE m.deal_id = d.id "
              " ORDER BY m.id DESC LIMIT 1) AS last_message, "
              "(SELECT m.sender_id FROM messages m WHERE m.deal_id = d.id "
              " ORDER BY m.id DESC LIMIT 1) AS last_sender "
              "FROM deals d JOIN businesses b ON b.id = d.business_id "
              "JOIN users s ON s.id = b.seller_id JOIN users u ON u.id = d.buyer_id ")

    def __init__(self, row):
        super().__init__(row["id"])
        self._row = row

    business_id = property(lambda self: self._row["business_id"])
    buyer_id = property(lambda self: self._row["buyer_id"])
    seller_id = property(lambda self: self._row["seller_id"])
    title = property(lambda self: self._row["title"])
    price = property(lambda self: self._row["price"])
    status = property(lambda self: self._row["status"])
    updated_at = property(lambda self: self._row["updated_at"])
    unread = property(lambda self: self._row.get("unread", 0))
    last_message = property(lambda self: self._row.get("last_message") or "")

    def your_turn(self, user_id):
        """Open deal where the other person wrote last."""
        sender = self._row.get("last_sender")
        return self.status in OPEN and sender is not None and sender != user_id

    @property
    def is_open(self):
        return self.status in OPEN

    @property
    def label(self):
        return STATUS_LABELS.get(self.status, self.status)

    def other_name(self, user_id):
        return self._row["seller_name" if user_id == self.buyer_id else "buyer_name"]

    def next_statuses(self, user_id):
        """What this person may change the deal to. Only the seller can close it."""
        if self.status not in OPEN:
            return []
        if user_id == self.buyer_id:
            return ["withdrawn"]
        steps = ["negotiating"] if self.status == "interested" else []
        return steps + ["closed", "declined"]

    def to_dict(self):
        return {"id": self._id, "title": self.title, "status": self.status}

    @classmethod
    def from_row(cls, row):
        return cls(row)

    @classmethod
    def find_for(cls, deal_id, user_id):
        """The deal, only if this user is its buyer or seller."""
        row = cls._db().fetch_one(
            cls.SELECT + "WHERE d.id = %s AND (d.buyer_id = %s OR b.seller_id = %s)",
            (user_id, deal_id, user_id, user_id))
        return cls.from_row(row) if row else None

    @classmethod
    def all_for(cls, user_id):
        rows = cls._db().fetch_all(
            cls.SELECT + "WHERE d.buyer_id = %s OR b.seller_id = %s "
            "ORDER BY d.updated_at DESC, d.id DESC", (user_id, user_id, user_id))
        return [cls.from_row(r) for r in rows]

    @classmethod
    def open_for(cls, business_id, buyer_id):
        """Create the deal, or return the existing one (a withdrawn deal is reopened)."""
        cls._db().execute(
            "INSERT INTO deals (business_id, buyer_id) VALUES (%s, %s) "
            "ON DUPLICATE KEY UPDATE status = IF(status = 'withdrawn', 'interested', status)",
            (business_id, buyer_id))
        row = cls._db().fetch_one(
            "SELECT id FROM deals WHERE business_id = %s AND buyer_id = %s",
            (business_id, buyer_id))
        return row["id"]

    def set_status(self, status):
        _, changed = self._db().execute(
            "UPDATE deals SET status = %s WHERE id = %s AND status = %s",
            (status, self._id, self.status))
        if changed and status == "closed":
            self._db().execute("UPDATE businesses SET status = 'sold' WHERE id = %s",
                               (self.business_id,))
            self._db().execute(
                "UPDATE deals SET status = 'declined' WHERE business_id = %s AND id <> %s "
                "AND status IN ('interested', 'negotiating')", (self.business_id, self._id))
        return bool(changed)
