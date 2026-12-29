from app.models.record import Record


class DocumentLog(Record):
    """Who did what with the documents of a seller, also who was turned away."""

    TABLE = "document_log"
    LABELS = {"uploaded": "Uploaded", "viewed": "Viewed", "downloaded": "Downloaded", "denied": "Tried to open, not allowed",
              "access": "Changed who can open it", "deleted": "Deleted"}

    @property
    def label(self):
        return self.LABELS[self.action]

    @classmethod
    def record(cls, document, actor_id, action, ip_address):
        cls._db().execute(
            "INSERT INTO document_log (owner_id, actor_id, name, action, ip_address) VALUES (%s, %s, %s, %s, %s)",
            (document.seller_id, actor_id, document.name, action, ip_address))

    @classmethod
    def for_owner(cls, owner_id, limit=50):
        return cls._all("SELECT g.*, u.full_name AS actor_name FROM document_log g LEFT JOIN users u ON u.id = g.actor_id "
                        "WHERE g.owner_id = %s ORDER BY g.id DESC LIMIT %s", (owner_id, limit))
