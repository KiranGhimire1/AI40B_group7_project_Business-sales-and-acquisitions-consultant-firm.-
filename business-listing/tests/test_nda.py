"""NDA signing: a signature needs the right name, is kept once and is shown to the seller."""
import unittest

from app.models import NdaSignature, Notification
from tests.live import LiveCase

PAGE = "/listings/2/nda"  # CloudLedger, sold by Sarah
GOOD = {"signature": "Michael Ross", "agree": "1"}


class NdaTest(LiveCase):
    def setUp(self):
        super().setUp()
        self.db.execute("DELETE FROM nda_signatures")
        self.db.execute("DELETE FROM notifications")
        self.buyer = self.person("buyer")

    def signature(self):
        return NdaSignature.for_listing_and_user(2, self.buyer.id)

    def test_signing(self):
        browser = self.browser("buyer")
        self.assertIn("Read and sign the NDA", browser.get("/listings/2"))
        browser.post(PAGE, **{**GOOD, "signature": "  michael   ross "})
        self.assertIn("You signed this agreement", browser.get(PAGE))
        self.assertEqual(self.signature().ip_address, "127.0.0.1")
        self.assertIn("CloudLedger", browser.get("/ndas"))
        self.assertIn("michael   ross", self.browser("sarah").get("/ndas"))
        self.assertEqual(Notification.for_user(self.person("sarah").id)[0].message, "A buyer signed your NDA")

    def test_the_first_signature_stays(self):
        self.browser("buyer").post(PAGE, **GOOD)
        first = self.signature().to_dict()
        self.browser("buyer").post(PAGE, **{**GOOD, "signature": "Somebody Else"})
        self.assertEqual(self.signature().to_dict(), first)

    def test_wrong_input(self):
        browser = self.browser("buyer")
        self.assertIn("exactly as it is in your profile", browser.post(PAGE, 400, signature="Mike", agree="1"))
        self.assertIn("Tick the box", browser.post(PAGE, 400, signature="Michael Ross"))
        browser.post(PAGE, 400, token=False, **GOOD)
        self.assertIsNone(self.signature())

    def test_who_cannot_sign(self):
        self.browser().post(PAGE, 302, **GOOD)
        self.browser("sarah").post(PAGE, 403, signature="Sarah Chen", agree="1")
        self.browser("buyer").post("/listings/9999/nda", 404, **GOOD)
        self.db.execute("UPDATE listings SET verification = 'pending' WHERE id = 2")
        self.browser("buyer").post(PAGE, 404, **GOOD)
        self.db.execute("UPDATE listings SET verification = 'approved' WHERE id = 2")


if __name__ == "__main__":
    unittest.main()
