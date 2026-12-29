from app.models.record import Record


class SupportTicket(Record):
    """A question to the support team. A reply opens it again, an answer from an administrator marks it answered."""

    TABLE = "support_tickets"
    CATEGORIES = {"account": "My account", "listing": "A listing", "deal": "A deal", "payment": "A payment",
                  "other": "Something else"}
    STATUSES = {"open": "Open", "answered": "Answered", "closed": "Closed"}
    SELECT = "SELECT t.*, u.full_name, u.email FROM support_tickets t JOIN users u ON u.id = t.user_id "

    @property
    def status_label(self):
        return self.STATUSES[self.status]

    @property
    def category_label(self):
        return self.CATEGORIES[self.category]

    @classmethod
    def find_by_id(cls, ticket_id):
        return cls._one(cls.SELECT + "WHERE t.id = %s", (ticket_id,))

    @classmethod
    def for_user(cls, user_id):
        return cls._all(cls.SELECT + "WHERE t.user_id = %s ORDER BY t.updated_at DESC, t.id DESC", (user_id,))

    @classmethod
    def queue(cls, status):
        """For administrators. The ones that wait longest come first."""
        return cls._all(cls.SELECT + "WHERE t.status = %s ORDER BY t.updated_at, t.id LIMIT 100", (status,))

    @classmethod
    def counts(cls):
        rows = cls._db().fetch_all("SELECT status, COUNT(*) AS total FROM support_tickets GROUP BY status")
        return {**dict.fromkeys(cls.STATUSES, 0), **{row["status"]: row["total"] for row in rows}}

    @classmethod
    def ask(cls, user_id, subject, category, body):
        with cls._db().transaction() as cur:
            cur.execute("INSERT INTO support_tickets (user_id, subject, category) VALUES (%s, %s, %s)",
                        (user_id, subject, category))
            new_id = cur.lastrowid
            cur.execute("INSERT INTO ticket_replies (ticket_id, author_id, body) VALUES (%s, %s, %s)",
                        (new_id, user_id, body))
        return cls.find_by_id(new_id)

    def replies(self):
        return self._db().fetch_all(
            "SELECT r.author_id AS sender_id, r.id, r.body, r.created_at, u.full_name, r.author_id <> %s AS from_team "
            "FROM ticket_replies r JOIN users u ON u.id = r.author_id WHERE r.ticket_id = %s ORDER BY r.id",
            (self.user_id, self.id))

    def reply(self, author_id, body):
        with self._db().transaction() as cur:
            cur.execute("INSERT INTO ticket_replies (ticket_id, author_id, body) VALUES (%s, %s, %s)",
                        (self.id, author_id, body))
            cur.execute("UPDATE support_tickets SET status = %s, updated_at = NOW() WHERE id = %s",
                        ("open" if author_id == self.user_id else "answered", self.id))

    def close(self):
        self._db().execute("UPDATE support_tickets SET status = 'closed' WHERE id = %s", (self.id,))
