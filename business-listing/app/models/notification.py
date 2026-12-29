from app.models.record import Record


class Notification(Record):
    """Tells one person that something happened, with a link to it."""

    TABLE = "notifications"
    ICONS = {"listing": "shield", "message": "mail", "match": "heart", "deal": "briefcase", "document": "file",
             "meeting": "calendar", "support": "help", "review": "star", "payment": "cash"}

    @property
    def icon(self):
        return self.ICONS[self.kind]

    @classmethod
    def send(cls, user_id, kind, message, link, detail=""):
        cls._db().execute(
            "INSERT INTO notifications (user_id, kind, message, detail, link) VALUES (%s, %s, %s, %s, %s)",
            (user_id, kind, message, detail[:160], link))

    @classmethod
    def for_user(cls, user_id, limit=60):
        return cls._all("SELECT * FROM notifications WHERE user_id = %s ORDER BY id DESC LIMIT %s", (user_id, limit))

    @classmethod
    def unread_count(cls, user_id):
        return cls._db().fetch_value(
            "SELECT COUNT(*) FROM notifications WHERE user_id = %s AND is_read = 0", (user_id,), 0)

    @classmethod
    def open(cls, notification_id, user_id):
        """Marks one as read. Returns None when it belongs to somebody else."""
        found = cls._one("SELECT * FROM notifications WHERE id = %s AND user_id = %s", (notification_id, user_id))
        if found:
            cls._db().execute("UPDATE notifications SET is_read = 1 WHERE id = %s", (notification_id,))
        return found

    @classmethod
    def mark_all_read(cls, user_id):
        cls._db().execute("UPDATE notifications SET is_read = 1 WHERE user_id = %s AND is_read = 0", (user_id,))
