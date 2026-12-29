"""The due diligence checklist: when it opens, who ticks, and notes from both sides."""
import unittest

from app.models import DiligenceItem, Notification
from app.models.services.checklist_template import ChecklistTemplate
from tests.live import LiveCase


class ChecklistTest(LiveCase):
    def setUp(self):
        super().setUp()
        self.db.execute("DELETE FROM deals")
        self.db.execute("DELETE FROM notifications")
        self.buyer, self.seller = self.person("buyer"), self.person("sarah")
        self.deal, _ = self.db.execute("INSERT INTO deals (listing_id, buyer_id, offer, stage) VALUES (2, %s, 5, 'diligence')",
                                       (self.buyer.id,))
        self.page = f"/deals/{self.deal}/checklist"

    def first(self):
        self.browser("buyer").get(self.page)
        return DiligenceItem.of_deal(self.deal)[0]

    def stage(self, name):
        self.db.execute("UPDATE deals SET stage = %s WHERE id = %s", (name, self.deal))

    def test_the_list_fits_the_industry_and_is_made_once(self):
        page = self.browser("buyer").get(self.page)
        self.assertIn("Owner of the source code", page)
        self.assertNotIn("Licence to sell alcohol", page)
        count = len(DiligenceItem.of_deal(self.deal))
        self.browser("sarah").get(self.page)
        self.assertEqual(len(DiligenceItem.of_deal(self.deal)), count)
        self.assertEqual(count, len(ChecklistTemplate.build("Software & SaaS")))

    def test_ticking_and_unticking(self):
        item = self.first()
        self.browser("buyer").post(f"{self.page}/{item.id}/tick", 200, done="1")
        self.assertEqual(DiligenceItem.progress(self.deal)[0], 1)
        self.assertIn("1 / ", self.browser("sarah").get(f"/deals/{self.deal}"))
        self.browser("buyer").post(f"{self.page}/{item.id}/tick", 200, done="false")
        self.assertEqual(DiligenceItem.progress(self.deal)[0], 0)

    def test_only_the_buyer_ticks_but_both_write_notes(self):
        item = self.first()
        self.browser("sarah").post(f"{self.page}/{item.id}/tick", 403, done="1")
        self.browser("sarah").post(f"{self.page}/{item.id}/note", body="The audit is in the documents.")
        self.assertIn("The audit is in the documents.", self.browser("buyer").get(self.page))
        self.assertEqual(Notification.unread_count(self.buyer.id), 1)
        self.browser("buyer").post(f"{self.page}/{item.id}/note", body=" ")
        self.assertEqual(len(DiligenceItem.notes_of_deal(self.deal)[item.id]), 1)

    def test_own_checks(self):
        self.first()
        self.browser("buyer").post(self.page, title="Visit the office")
        self.assertIn("Visit the office", self.browser("sarah").get(self.page))
        self.browser("sarah").post(self.page, 403, title="Mine")
        self.browser("buyer").post(self.page, 400, token=False, title="Mine")

    def test_when_it_is_closed(self):
        item = self.first()
        self.stage("closed")
        self.browser("buyer").get(self.page)
        self.browser("buyer").post(f"{self.page}/{item.id}/tick", 403, done="1")
        for stage in ("offer", "negotiation", "declined"):
            self.stage(stage)
            self.browser("buyer").get(self.page, 404)

    def test_others_are_kept_out(self):
        item = self.first()
        for who in ("consultant", "admin"):
            self.browser(who).get(self.page, 404)
            self.browser(who).post(f"{self.page}/{item.id}/note", 404, body="Hello")
        self.browser().get(self.page, 302)
        self.browser("buyer").post(f"{self.page}/999999/tick", 404, done="1")


if __name__ == "__main__":
    unittest.main()
