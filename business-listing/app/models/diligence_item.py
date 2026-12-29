from app.models.record import Record


class DiligenceItem(Record):
    """One thing the buyer checks in a deal, with the notes of both sides."""

    TABLE = "diligence_items"
    OWN = "Your own checks"

    @property
    def is_done(self):
        return self.done_at is not None

    @classmethod
    def start(cls, deal_id, template):
        """Copies the template once. Later calls change nothing, because every position is unique in a deal."""
        with cls._db().transaction() as cur:
            cur.execute("SELECT COUNT(*) AS found FROM diligence_items WHERE deal_id = %s", (deal_id,))
            if cur.fetchone()["found"]:
                return
            cur.executemany("INSERT IGNORE INTO diligence_items (deal_id, position, category, title, hint) "
                            "VALUES (%s, %s, %s, %s, %s)",
                            [(deal_id, number, *item) for number, item in enumerate(template, 1)])

    @classmethod
    def of_deal(cls, deal_id):
        return cls._all("SELECT * FROM diligence_items WHERE deal_id = %s ORDER BY position", (deal_id,))

    @classmethod
    def find_in(cls, deal_id, item_id):
        return cls._one("SELECT * FROM diligence_items WHERE id = %s AND deal_id = %s", (item_id, deal_id))

    @classmethod
    def progress(cls, deal_id):
        """(done, all)"""
        row = cls._db().fetch_one("SELECT COUNT(done_at) AS done, COUNT(*) AS total FROM diligence_items "
                                  "WHERE deal_id = %s", (deal_id,))
        return row["done"], row["total"]

    @classmethod
    def add(cls, deal_id, title):
        cls._db().execute(
            "INSERT INTO diligence_items (deal_id, position, category, title, is_own) "
            "SELECT %s, COALESCE(MAX(position), 0) + 1, %s, %s, 1 FROM diligence_items WHERE deal_id = %s",
            (deal_id, cls.OWN, title, deal_id))

    def tick(self, done):
        self._db().execute("UPDATE diligence_items SET done_at = IF(%s, COALESCE(done_at, NOW()), NULL) WHERE id = %s",
                           (done, self.id))

    def add_note(self, author_id, body):
        self._db().execute("INSERT INTO diligence_notes (item_id, author_id, body) VALUES (%s, %s, %s)",
                           (self.id, author_id, body))

    @classmethod
    def notes_of_deal(cls, deal_id):
        """{item id: [notes, oldest first]}"""
        notes = {}
        for row in cls._db().fetch_all(
                "SELECT n.*, u.full_name AS author_name FROM diligence_notes n JOIN users u ON u.id = n.author_id "
                "JOIN diligence_items i ON i.id = n.item_id WHERE i.deal_id = %s ORDER BY n.id", (deal_id,)):
            notes.setdefault(row["item_id"], []).append(row)
        return notes
