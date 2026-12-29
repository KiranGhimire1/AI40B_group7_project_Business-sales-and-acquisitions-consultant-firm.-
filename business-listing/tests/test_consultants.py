"""Consultant profiles and reviews."""
import unittest
from datetime import timedelta

from app.models import Consultant, ConsultantReview, Meeting, Notification
from app.models.utils.clock import nepal_now
from tests.live import LiveCase

PROFILE = {"headline": "Tax for shops", "about": "I keep the books of forty shops in Kathmandu.", "skills": ["tax", "legal"],
           "location": "Lalitpur", "languages": "Nepali", "years": "8", "rate": "2500", "is_visible": "1"}


class ConsultantCase(LiveCase):
    def setUp(self):
        super().setUp()
        for table in ("consultant_reviews", "meetings", "notifications"):
            self.db.execute(f"DELETE FROM {table}")
        self.priya, self.buyer = self.person("consultant"), self.person("buyer")
        self.page = f"/consultants/{self.priya.id}"


class ProfileTest(ConsultantCase):
    def test_visitors_find_consultants(self):
        self.assertIn("Priya Sharma", self.browser().get("/consultants"))
        self.assertIn("Priya Sharma", self.browser().get("/consultants?skill=valuation"))
        self.assertNotIn("Priya Sharma", self.browser().get("/consultants?skill=legal"))
        self.assertIn("Ask for a meeting", self.browser().get(self.page))

    def test_a_consultant_changes_the_page(self):
        before = Consultant.own(self.priya.id).to_dict()
        browser = self.browser("consultant")
        browser.post("/consultants/me", **PROFILE)
        self.assertIn("Tax for shops", self.browser().get("/consultants?skill=legal"))
        browser.post("/consultants/me", **{**PROFILE, "is_visible": "0"})
        self.browser().get(self.page, 404)
        self.assertIn("Tax for shops", browser.get("/consultants/me"))
        browser.post("/consultants/me", **{**PROFILE, "headline": before["headline"], "skills": ["sale", "valuation", "diligence"]})

    def test_wrong_input(self):
        for wrong in ({"headline": ""}, {"about": "Short"}, {"skills": ["magic"]}, {"years": "-1"}, {"rate": "free"},
                      {"rate": "nan"}, {"location": ""}):
            with self.subTest(wrong=wrong):
                self.browser("consultant").post("/consultants/me", 400, **{**PROFILE, **wrong})

    def test_only_consultants_have_a_page(self):
        self.browser("buyer").get("/consultants/me", 403)
        self.browser("buyer").post("/consultants/me", 403, **PROFILE)
        self.browser().get("/consultants/me", 302)
        self.browser().get(f"/consultants/{self.buyer.id}", 404)

    def test_asking_for_a_meeting(self):
        self.assertIn("Priya Sharma", self.browser("sarah").get(f"/meetings/new?consultant={self.priya.id}"))
        start = (nepal_now() + timedelta(days=3)).isoformat(timespec="minutes")
        self.browser("sarah").post("/meetings/new", title="First talk", start=start, minutes="30", remind="0",
                                   consultant=str(self.priya.id), people=[str(self.priya.id)])
        self.assertEqual(Notification.for_user(self.priya.id)[0].message, "You are invited to a meeting")


class ReviewTest(ConsultantCase):
    GOOD = {"stars": "4", "body": "Clear answers and quick replies."}

    def meet(self, consultant_says="yes", days=-1):
        meeting = Meeting.plan(self.buyer.id, "Talk", "", "", nepal_now() + timedelta(days=days), 60, 0, {self.priya.id})
        meeting.answer_as(self.priya.id, consultant_says)

    def review(self):
        self.meet()
        self.browser("buyer").post(f"{self.page}/review", **self.GOOD)
        return ConsultantReview.by_author(self.priya.id, self.buyer.id)

    def test_only_after_a_real_meeting(self):
        self.browser("buyer").post(f"{self.page}/review", 403, **self.GOOD)
        self.meet(days=2)
        self.meet(consultant_says="no")
        self.meet(consultant_says="waiting")
        self.browser("buyer").post(f"{self.page}/review", 403, **self.GOOD)
        self.review()
        self.assertIn("Clear answers", self.browser().get(self.page))
        self.assertEqual(float(Consultant.find_public(self.priya.id).stars), 4)

    def test_one_review_for_each_person(self):
        self.review()
        self.browser("buyer").post(f"{self.page}/review", **{**self.GOOD, "stars": "2"})
        self.assertEqual([review.stars for review in ConsultantReview.of_consultant(self.priya.id)], [2])
        self.browser("buyer").post(f"{self.page}/review/delete")
        self.assertEqual(ConsultantReview.of_consultant(self.priya.id), [])

    def test_wrong_input_and_own_page(self):
        self.meet()
        for wrong in ({"stars": "6"}, {"stars": ""}, {"body": "Good"}):
            self.browser("buyer").post(f"{self.page}/review", 400, **{**self.GOOD, **wrong})
        self.browser("consultant").post(f"{self.page}/review", 403, **self.GOOD)
        self.browser().post(f"{self.page}/review", 302, **self.GOOD)

    def test_reports_go_to_the_administrators(self):
        review = self.review()
        self.browser("buyer").post(f"/reviews/{review.id}/report", 404, reason="Mine")
        self.browser("consultant").post(f"/reviews/{review.id}/report", reason="We never met.")
        self.assertIn("We never met.", self.browser("admin").get("/admin/reviews"))
        self.browser("consultant").post(f"/admin/reviews/{review.id}", 403, hide="1")
        self.browser("admin").post(f"/admin/reviews/{review.id}", hide="1")
        self.assertNotIn("Clear answers", self.browser().get(self.page))
        self.browser("buyer").post(f"{self.page}/review", **self.GOOD)
        self.assertNotIn("Clear answers", self.browser().get(self.page), "writing again does not bring it back")
        self.assertIn("No reports", self.browser("admin").get("/admin/reviews"))

    def test_a_review_can_stay(self):
        review = self.review()
        self.browser("consultant").post(f"/reviews/{review.id}/report", reason="Too few stars.")
        self.browser("admin").post(f"/admin/reviews/{review.id}")
        self.assertIn("Clear answers", self.browser().get(self.page))


if __name__ == "__main__":
    unittest.main()
