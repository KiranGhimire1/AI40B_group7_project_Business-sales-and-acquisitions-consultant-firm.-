"""The calendar: planning, answers, moving, cancelling and reminders."""
import unittest
from datetime import timedelta

from app.models import Meeting, Notification
from app.models.utils.clock import nepal_now
from tests.live import LiveCase


class CalendarTest(LiveCase):
    def setUp(self):
        super().setUp()
        self.db.execute("DELETE FROM meetings")
        self.db.execute("DELETE FROM notifications")
        self.sarah, self.buyer = self.person("sarah"), self.person("buyer")
        self.start = (nepal_now() + timedelta(days=2)).replace(hour=11, minute=0, second=0)

    def plan(self, who="sarah", expect=302, **form):
        return self.browser(who).post("/meetings/new", expect, **{
            "title": "Visit the shop", "start": self.start.isoformat(timespec="minutes"), "minutes": "60",
            "remind": "60", "place": "Thamel", "emails": "michael@bizznalatics.com", **form})

    def meeting(self, who="sarah"):
        found = Meeting.between(self.person(who).id, self.start.date(), self.start.date())
        return found[0] if found else None

    def test_an_invitation_and_the_answer(self):
        self.plan()
        meeting = self.meeting()
        self.assertEqual(meeting.end_at - meeting.start_at, timedelta(hours=1))
        self.assertEqual(Notification.for_user(self.buyer.id)[0].message, "You are invited to a meeting")
        self.browser("buyer").post(f"/meetings/{meeting.id}/answer", answer="yes")
        self.assertIn("Coming", self.browser("sarah").get(f"/meetings/{meeting.id}"))
        self.browser("buyer").post(f"/meetings/{meeting.id}/answer", answer="no")
        self.assertIsNone(self.meeting("buyer"), "declined meetings leave the calendar")

    def test_all_three_views(self):
        self.plan()
        for view in ("month", "week", "day"):
            self.assertIn("Visit the shop", self.browser("buyer").get(f"/calendar?view={view}&date={self.start.date()}"))
        for odd in ("date=2026-13-45", "date=0001-01-01", "date=9999-12-31", "view=year"):
            self.browser("buyer").get(f"/calendar?{odd}")

    def test_moving_asks_everybody_again(self):
        self.plan()
        meeting = self.meeting()
        self.browser("buyer").post(f"/meetings/{meeting.id}/answer", answer="yes")
        later = self.start + timedelta(hours=3)
        self.browser("sarah").post(f"/meetings/{meeting.id}/move", start=later.isoformat(timespec="minutes"), minutes="30")
        meeting = self.meeting("buyer")
        self.assertEqual((meeting.start_at, meeting.minutes, meeting.answer), (later, 30, "waiting"))
        self.assertEqual(Notification.for_user(self.buyer.id)[0].message, "A meeting has a new time")

    def test_cancelling(self):
        self.plan()
        meeting = self.meeting()
        self.browser("sarah").post(f"/meetings/{meeting.id}/cancel")
        self.assertTrue(self.meeting().is_cancelled)
        self.browser("buyer").post(f"/meetings/{meeting.id}/answer", 400, answer="yes")

    def test_only_the_planner_changes_it_and_others_do_not_see_it(self):
        self.plan()
        page = f"/meetings/{self.meeting().id}"
        self.browser("buyer").post(f"{page}/cancel", 403)
        self.browser("buyer").post(f"{page}/move", 403, start="2030-01-01T10:00", minutes="30")
        for who in ("consultant", "admin"):
            self.browser(who).get(page, 404)
            self.browser(who).post(f"{page}/answer", 404, answer="yes")
        self.browser().get(page, 302)
        self.browser("sarah").post(f"{page}/cancel", 400, token=False)

    def test_wrong_input(self):
        past = (nepal_now() - timedelta(hours=1)).isoformat(timespec="minutes")
        for wrong in ({"title": ""}, {"start": past}, {"start": "soon"}, {"start": "2090-01-01T10:00"}, {"minutes": "7"},
                      {"remind": "x"}, {"emails": "nobody@example.com"}, {"place": "x" * 201}):
            with self.subTest(wrong=wrong):
                self.plan(expect=400, **wrong)
        self.assertIsNone(self.meeting())

    def test_only_contacts_can_be_picked_by_number(self):
        admin = self.person("admin")
        self.plan(emails="", people=[str(admin.id), str(self.buyer.id)])
        self.assertEqual({person["user_id"] for person in self.meeting().people()}, {self.sarah.id, self.buyer.id})

    def test_one_reminder(self):
        self.plan()
        self.db.execute("DELETE FROM notifications")
        self.browser("buyer").get("/calendar")
        self.assertEqual(Notification.unread_count(self.buyer.id), 0, "too early")
        soon = nepal_now() + timedelta(minutes=50)
        self.db.execute("UPDATE meetings SET start_at = %s, end_at = %s", (soon, soon + timedelta(hours=1)))
        self.browser("buyer").get("/calendar")
        self.browser("buyer").get("/calendar")
        self.assertEqual([note.message for note in Notification.for_user(self.buyer.id)], ["A meeting starts soon"])


if __name__ == "__main__":
    unittest.main()
