"""Conversations: a buyer writes, the seller answers, and nobody else can read along."""
import unittest

from app.models import MessageThread, Notification
from tests.live import LiveCase


class MessageTest(LiveCase):
    def setUp(self):
        super().setUp()
        for table in ("inquiry_replies", "inquiries", "notifications"):
            self.db.execute(f"DELETE FROM {table}")
        self.buyer, self.seller = self.person("buyer"), self.person("sarah")
        self.browser("buyer").post("/listings/2/inquire", 200, message="Is the price open to talks?")
        self.thread = MessageThread.for_user(self.buyer.id)[0]
        self.page = f"/messages/{self.thread.id}"

    def test_both_sides_can_talk(self):
        self.assertEqual(MessageThread.unread_count(self.seller.id), 1)
        self.assertIn("Is the price open to talks?", self.browser("sarah").get(self.page))
        self.assertEqual(MessageThread.unread_count(self.seller.id), 0)
        self.browser("sarah").post(f"{self.page}/send", 200, body="Yes, up to a point.")
        self.assertEqual(MessageThread.unread_count(self.buyer.id), 1)
        self.assertIn("Yes, up to a point.", self.browser("buyer").get(self.page))
        self.assertEqual(MessageThread.unread_count(self.buyer.id), 0)

    def test_a_second_inquiry_continues_the_same_thread(self):
        self.browser("buyer").post("/listings/2/inquire", 200, message="And is the team staying?")
        self.assertEqual(len(MessageThread.for_user(self.buyer.id)), 1)
        self.assertEqual(MessageThread.unread_count(self.seller.id), 2)

    def test_new_messages_arrive_without_a_reload(self):
        self.browser("sarah").post(f"{self.page}/send", 200, body="Yes.")
        first = self.browser("buyer").client.get(f"{self.page}/new?after=0").get_json()
        self.assertIn("Yes.", first["html"])
        again = self.browser("buyer").client.get(f"{self.page}/new?after={first['last']}").get_json()
        self.assertIsNone(again["last"])

    def test_others_are_kept_out(self):
        for who in ("consultant", "admin"):
            self.browser(who).get(self.page, 404)
            self.browser(who).post(f"{self.page}/send", 404, body="Hello")
            self.browser(who).get(f"{self.page}/new", 404)
        self.browser().get(self.page, 302)

    def test_bad_messages_are_refused(self):
        self.browser("sarah").post(f"{self.page}/send", 400, body="   ")
        self.browser("sarah").post(f"{self.page}/send", 400, body="x" * 1001)
        self.browser("sarah").post(f"{self.page}/send", 400, token=False, body="Hello")

    def test_several_lines_make_one_notification(self):
        self.db.execute("DELETE FROM notifications")
        for line in ("One", "Two", "Three"):
            self.browser("sarah").post(f"{self.page}/send", 200, body=line)
        self.assertEqual(Notification.unread_count(self.buyer.id), 1)

    def test_text_is_shown_as_text(self):
        self.browser("sarah").post(f"{self.page}/send", 200, body="<script>alert(1)</script>")
        self.assertNotIn("<script>alert(1)", self.browser("buyer").get(self.page))

    def test_the_old_address_still_works(self):
        self.browser("buyer").get("/inquiries", 302)


if __name__ == "__main__":
    unittest.main()
