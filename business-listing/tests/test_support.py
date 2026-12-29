"""Customer support: asking, answering, and who may read a ticket."""
import unittest

from app.models import Notification, SupportTicket
from tests.live import LiveCase

QUESTION = {"subject": "Change my email", "category": "account", "body": "How do I change my email address?"}


class SupportTest(LiveCase):
    def setUp(self):
        super().setUp()
        self.db.execute("DELETE FROM support_tickets")
        self.db.execute("DELETE FROM notifications")
        self.buyer, self.admin = self.person("buyer"), self.person("admin")

    def ask(self):
        self.browser("buyer").post("/support", **QUESTION)
        return SupportTicket.for_user(self.buyer.id)[0]

    def test_a_question_and_its_answer(self):
        ticket = self.ask()
        self.assertEqual(Notification.for_user(self.admin.id)[0].message, "There is a new support question")
        self.assertIn("Change my email", self.browser("admin").get("/admin/support"))
        self.browser("admin").post(f"/support/{ticket.id}/reply", body="Write to us from the old address.")
        self.assertEqual(SupportTicket.find_by_id(ticket.id).status, "answered")
        self.assertEqual(Notification.for_user(self.buyer.id)[0].message, "Support has answered you")
        page = self.browser("buyer").get(f"/support/{ticket.id}")
        self.assertIn("Support team", page)
        self.assertNotIn("Asha Gurung", page)
        self.browser("buyer").post(f"/support/{ticket.id}/reply", body="Thank you.")
        self.assertEqual(SupportTicket.find_by_id(ticket.id).status, "open")

    def test_closing(self):
        ticket = self.ask()
        self.browser("buyer").post(f"/support/{ticket.id}/close")
        self.assertEqual(SupportTicket.counts()["closed"], 1)
        self.assertIn("Change my email", self.browser("admin").get("/admin/support?status=closed"))

    def test_wrong_input(self):
        for wrong in ({"subject": ""}, {"category": "x"}, {"body": "Hi"}, {"body": "x" * 2001}):
            self.browser("buyer").post("/support", 400, **{**QUESTION, **wrong})
        self.browser("buyer").post("/support", 400, token=False, **QUESTION)
        ticket = self.ask()
        self.browser("buyer").post(f"/support/{ticket.id}/reply", body=" ")
        self.assertEqual(len(ticket.replies()), 1)

    def test_others_are_kept_out(self):
        ticket = self.ask()
        self.browser("seller").get(f"/support/{ticket.id}", 404)
        self.browser("seller").post(f"/support/{ticket.id}/reply", 404, body="Hello")
        self.browser("seller").post(f"/support/{ticket.id}/close", 404)
        self.browser("seller").get("/admin/support", 403)
        self.browser().get("/support", 302)


if __name__ == "__main__":
    unittest.main()
