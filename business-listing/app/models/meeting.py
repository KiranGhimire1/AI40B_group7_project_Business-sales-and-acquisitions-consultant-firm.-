from datetime import timedelta

from app.models.record import Record
from app.models.utils.clock import nepal_now


class Meeting(Record):
    """A meeting in the calendar, with the people who were asked to come."""

    TABLE = "meetings"
    LENGTHS = {15: "15 minutes", 30: "30 minutes", 45: "45 minutes", 60: "1 hour", 90: "1 and a half hours",
               120: "2 hours", 180: "3 hours", 480: "The whole day"}
    REMINDERS = {0: "No reminder", 15: "15 minutes before", 60: "1 hour before", 1440: "1 day before"}
    ANSWERS = {"waiting": "No answer yet", "yes": "Coming", "no": "Not coming"}
    MAX_PEOPLE = 10
    # Every meeting this person is in, with their own answer.
    SELECT = ("SELECT m.*, p.answer, o.full_name AS owner_name FROM meetings m "
              "JOIN meeting_people p ON p.meeting_id = m.id AND p.user_id = %s JOIN users o ON o.id = m.owner_id ")

    @property
    def is_cancelled(self):
        return self.status == "cancelled"

    @property
    def is_over(self):
        return self.end_at <= nepal_now()

    @property
    def minutes(self):
        return int((self.end_at - self.start_at).total_seconds() // 60)

    @classmethod
    def between(cls, user_id, first, last):
        """Meetings that touch the days first to last, soonest first. Those the person declined are left out."""
        return cls._all(cls.SELECT + "WHERE m.start_at < %s AND m.end_at > %s AND p.answer <> 'no' "
                        "ORDER BY m.start_at, m.id", (user_id, last + timedelta(days=1), first))

    @classmethod
    def find_for(cls, meeting_id, user_id):
        return cls._one(cls.SELECT + "WHERE m.id = %s", (user_id, meeting_id))

    def people(self):
        rows = self._db().fetch_all(
            "SELECT p.user_id, p.answer, u.full_name FROM meeting_people p JOIN users u ON u.id = p.user_id "
            "WHERE p.meeting_id = %s ORDER BY p.user_id <> %s, u.full_name", (self.id, self.owner_id))
        return [{**row, "label": self.ANSWERS[row["answer"]]} for row in rows]

    def others(self, user_id):
        """The ids of everybody else who has not declined."""
        return [person["user_id"] for person in self.people() if person["user_id"] != user_id and person["answer"] != "no"]

    @classmethod
    def contacts(cls, user_id):
        """People this person already talks to or has a deal with: {id: name}"""
        rows = cls._db().fetch_all(
            "SELECT DISTINCT u.id, u.full_name FROM users u JOIN ("
            "SELECT l.seller_id AS id FROM inquiries i JOIN listings l ON l.id = i.listing_id WHERE i.sender_id = %s "
            "UNION SELECT i.sender_id FROM inquiries i JOIN listings l ON l.id = i.listing_id WHERE l.seller_id = %s "
            "UNION SELECT l.seller_id FROM deals d JOIN listings l ON l.id = d.listing_id WHERE d.buyer_id = %s "
            "UNION SELECT d.buyer_id FROM deals d JOIN listings l ON l.id = d.listing_id WHERE l.seller_id = %s"
            ") known ON known.id = u.id WHERE u.id <> %s AND u.is_active = 1 ORDER BY u.full_name", (user_id,) * 5)
        return {row["id"]: row["full_name"] for row in rows}

    @classmethod
    def plan(cls, owner_id, title, place, notes, start, minutes, remind, people):
        with cls._db().transaction() as cur:
            cur.execute("INSERT INTO meetings (owner_id, title, place, notes, start_at, end_at, remind) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                        (owner_id, title, place, notes, start, start + timedelta(minutes=minutes), remind))
            new_id = cur.lastrowid
            cur.executemany("INSERT INTO meeting_people (meeting_id, user_id, answer) VALUES (%s, %s, %s)",
                            [(new_id, owner_id, "yes"), *((new_id, user_id, "waiting") for user_id in people)])
        return cls.find_for(new_id, owner_id)

    def move(self, start, minutes):
        """A new time. Everybody is asked again and reminded again."""
        with self._db().transaction() as cur:
            cur.execute("UPDATE meetings SET start_at = %s, end_at = %s WHERE id = %s",
                        (start, start + timedelta(minutes=minutes), self.id))
            cur.execute("UPDATE meeting_people SET reminded = 0, answer = IF(user_id = %s, 'yes', 'waiting') "
                        "WHERE meeting_id = %s", (self.owner_id, self.id))

    def cancel(self):
        self._db().execute("UPDATE meetings SET status = 'cancelled' WHERE id = %s", (self.id,))

    def answer_as(self, user_id, answer):
        self._db().execute("UPDATE meeting_people SET answer = %s WHERE meeting_id = %s AND user_id = %s",
                           (answer, self.id, user_id))

    @classmethod
    def due_reminders(cls, user_id):
        """Meetings that start soon. Each one is given out once, also when two pages open at the same moment."""
        now = nepal_now()
        soon = cls._all(cls.SELECT + "WHERE m.status = 'planned' AND p.answer <> 'no' AND p.reminded = 0 AND m.remind > 0 "
                        "AND m.start_at > %s AND m.start_at <= %s + INTERVAL m.remind MINUTE", (user_id, now, now))
        return [meeting for meeting in soon if cls._db().execute(
            "UPDATE meeting_people SET reminded = 1 WHERE meeting_id = %s AND user_id = %s AND reminded = 0",
            (meeting.id, user_id))[1] == 1]
