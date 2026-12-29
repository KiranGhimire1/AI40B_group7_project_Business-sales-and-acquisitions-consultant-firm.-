from app.models.inquiry import Inquiry
from app.models.record import Record


class MessageThread(Record):
    """A conversation between a buyer and the seller of a listing. It begins with the buyer's inquiry."""

    TABLE = "inquiries"
    # One row per thread, seen by the person in the first three %s: who the other one is and what is unread.
    SEEN_BY = """
        SELECT i.id, i.listing_id, i.sender_id AS buyer_id, l.seller_id, l.title, i.message, i.created_at,
               IF(l.seller_id = %s, b.full_name, s.full_name) AS other_name,
               IF(l.seller_id = %s, i.sender_id, l.seller_id) AS other_id,
               COALESCE(r.body, i.message) AS last_message, COALESCE(r.created_at, i.created_at) AS last_at,
               (l.seller_id = %s AND i.status = 'new')
               + (SELECT COUNT(*) FROM inquiry_replies n
                  WHERE n.inquiry_id = i.id AND n.sender_id <> %s AND n.read_at IS NULL) AS unread
        FROM inquiries i
        JOIN listings l ON l.id = i.listing_id
        JOIN users b ON b.id = i.sender_id
        JOIN users s ON s.id = l.seller_id
        LEFT JOIN inquiry_replies r ON r.id = (SELECT MAX(id) FROM inquiry_replies WHERE inquiry_id = i.id)
        WHERE (l.seller_id = %s OR i.sender_id = %s)"""

    @classmethod
    def for_user(cls, user_id):
        return cls._all(cls.SEEN_BY + " ORDER BY last_at DESC, i.id DESC", (user_id,) * 6)

    @classmethod
    def find_for(cls, thread_id, user_id):
        """None when the thread does not exist or this person is not in it."""
        return cls._one(cls.SEEN_BY + " AND i.id = %s", (*(user_id,) * 6, thread_id))

    @classmethod
    def about(cls, listing_id, buyer_id):
        """The id of the conversation about this listing, or None."""
        return cls._db().fetch_value("SELECT id FROM inquiries WHERE listing_id = %s AND sender_id = %s "
                                     "ORDER BY id DESC LIMIT 1", (listing_id, buyer_id))

    @classmethod
    def start(cls, listing_id, buyer_id, message):
        """Continues the thread about this listing when there is one. Returns its id."""
        found = cls.about(listing_id, buyer_id)
        if found is None:
            return Inquiry.create(listing_id, buyer_id, message)
        cls.find_for(found, buyer_id).reply(buyer_id, message)
        return found

    def reply(self, sender_id, body):
        new_id, _ = self._db().execute(
            "INSERT INTO inquiry_replies (inquiry_id, sender_id, body) VALUES (%s, %s, %s)",
            (self.id, sender_id, body.strip()))
        if sender_id == self.seller_id:
            self._db().execute("UPDATE inquiries SET status = 'replied' WHERE id = %s", (self.id,))
        return new_id

    def unread_for_other(self):
        """True when the other person already had unread messages before the last one."""
        return self._db().fetch_value(
            "SELECT COUNT(*) FROM inquiry_replies WHERE inquiry_id = %s AND sender_id <> %s AND read_at IS NULL",
            (self.id, self.other_id), 0) > 1

    def messages(self, after=0):
        """Oldest first. Number 0 is the inquiry itself."""
        first = [] if after else [{"id": 0, "sender_id": self.buyer_id, "body": self.message,
                                   "created_at": self.created_at}]
        return first + self._db().fetch_all(
            "SELECT id, sender_id, body, created_at FROM inquiry_replies WHERE inquiry_id = %s AND id > %s "
            "ORDER BY id LIMIT 500", (self.id, after))

    def mark_read(self, reader_id):
        if reader_id == self.seller_id:
            self._db().execute("UPDATE inquiries SET status = 'read' WHERE id = %s AND status = 'new'", (self.id,))
        self._db().execute("UPDATE inquiry_replies SET read_at = NOW() "
                           "WHERE inquiry_id = %s AND sender_id <> %s AND read_at IS NULL", (self.id, reader_id))

    @classmethod
    def unread_count(cls, user_id):
        """How many messages wait for this person, in all threads."""
        replies = cls._db().fetch_value(
            "SELECT COUNT(*) FROM inquiry_replies r JOIN inquiries i ON i.id = r.inquiry_id "
            "JOIN listings l ON l.id = i.listing_id "
            "WHERE r.read_at IS NULL AND r.sender_id <> %s AND (l.seller_id = %s OR i.sender_id = %s)",
            (user_id, user_id, user_id), 0)
        return Inquiry.unread_count(user_id) + replies
