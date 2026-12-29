from app.models.record import Record
from app.models.utils.clock import nepal_now


class ConsultantReview(Record):
    """What a client says about a consultant. One for each client, and only after they really met."""

    TABLE = "consultant_reviews"
    SELECT = ("SELECT r.*, a.full_name AS author_name, c.full_name AS consultant_name FROM consultant_reviews r "
              "JOIN users a ON a.id = r.author_id JOIN users c ON c.id = r.consultant_id ")

    @classmethod
    def of_consultant(cls, consultant_id):
        return cls._all(cls.SELECT + "WHERE r.consultant_id = %s AND r.is_hidden = 0 ORDER BY r.id DESC", (consultant_id,))

    @classmethod
    def by_author(cls, consultant_id, author_id):
        return cls._one(cls.SELECT + "WHERE r.consultant_id = %s AND r.author_id = %s", (consultant_id, author_id))

    @classmethod
    def find_visible(cls, review_id):
        return cls._one(cls.SELECT + "WHERE r.id = %s AND r.is_hidden = 0", (review_id,))

    @classmethod
    def can_write(cls, consultant_id, author_id):
        """True after a meeting that both of them had said yes to."""
        return consultant_id != author_id and bool(cls._db().fetch_value(
            "SELECT COUNT(*) FROM meetings m JOIN meeting_people c ON c.meeting_id = m.id AND c.user_id = %s "
            "JOIN meeting_people a ON a.meeting_id = m.id AND a.user_id = %s "
            "WHERE m.status = 'planned' AND m.start_at < %s AND c.answer = 'yes' AND a.answer = 'yes'",
            (consultant_id, author_id, nepal_now()), 0))

    @classmethod
    def save(cls, consultant_id, author_id, stars, body):
        """Writes the review, or changes the one this person wrote before. A hidden one stays hidden."""
        cls._db().execute("INSERT INTO consultant_reviews (consultant_id, author_id, stars, body) VALUES (%s, %s, %s, %s) "
                          "AS new ON DUPLICATE KEY UPDATE stars = new.stars, body = new.body",
                          (consultant_id, author_id, stars, body))

    @classmethod
    def delete_own(cls, consultant_id, author_id):
        cls._db().execute("DELETE FROM consultant_reviews WHERE consultant_id = %s AND author_id = %s AND is_hidden = 0",
                          (consultant_id, author_id))

    # ---------- reports ----------
    def report(self, reporter_id, reason):
        """Returns False when this person had reported it already."""
        return self._db().execute("INSERT IGNORE INTO review_reports (review_id, reporter_id, reason) VALUES (%s, %s, %s)",
                                  (self.id, reporter_id, reason))[1] == 1

    @classmethod
    def reported(cls):
        """Visible reviews somebody complained about, with the reasons."""
        return cls._all(
            "SELECT r.*, a.full_name AS author_name, c.full_name AS consultant_name, "
            "GROUP_CONCAT(p.reason ORDER BY p.created_at SEPARATOR '\n') AS reasons FROM consultant_reviews r "
            "JOIN review_reports p ON p.review_id = r.id JOIN users a ON a.id = r.author_id "
            "JOIN users c ON c.id = r.consultant_id WHERE r.is_hidden = 0 GROUP BY r.id ORDER BY MIN(p.created_at)")

    def settle(self, hide):
        """An administrator hides the review or keeps it. Either way the reports are dealt with."""
        with self._db().transaction() as cur:
            cur.execute("UPDATE consultant_reviews SET is_hidden = %s WHERE id = %s", (hide, self.id))
            cur.execute("DELETE FROM review_reports WHERE review_id = %s", (self.id,))
