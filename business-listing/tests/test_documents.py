"""Secure documents: encryption, who may open them, what is accepted, and the log."""
import io
import unittest
import zipfile

from app.models import Document, DocumentLog, NdaSignature, Notification
from app.models.services.file_vault import FileVault
from tests.live import LiveCase

PDF = b"%PDF-1.4 the accounts of CloudLedger"
LISTING = 2  # CloudLedger, sold by Sarah


def package(inside):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as file:
        file.writestr(inside, "text")
    return data.getvalue()


class DocumentTest(LiveCase):
    def setUp(self):
        super().setUp()
        for table in ("documents", "document_log", "nda_signatures", "notifications"):
            self.db.execute(f"DELETE FROM {table}")
        self.sarah, self.buyer = self.person("sarah"), self.person("buyer")

    def upload(self, who="sarah", expect=302, name="accounts.pdf", data=PDF, **form):
        self.browser(who).post("/documents", expect, file=(io.BytesIO(data), name),
                               **{"listing_id": LISTING, "category": "financial", "audience": "nda", **form})
        found = Document.of_seller(self.sarah.id)
        return found[0] if found else None

    def sign(self, person):
        NdaSignature.sign(LISTING, person.id, person.full_name, "127.0.0.1")

    def test_the_file_is_encrypted_and_comes_back_the_same(self):
        document = self.upload()
        stored = self.db.fetch_one("SELECT * FROM documents WHERE id = %s", (document.id,))
        self.assertNotIn(b"CloudLedger", bytes(stored["content"]))
        reply = self.browser("sarah").client.get(f"/documents/{document.id}")
        self.assertEqual((reply.data, reply.mimetype), (PDF, "application/pdf"))
        self.assertIn("no-store", reply.headers["Cache-Control"])
        download = self.browser("sarah").client.get(f"/documents/{document.id}?download=1")
        self.assertTrue(download.headers["Content-Disposition"].startswith("attachment"))

    def test_buyers_need_a_signature(self):
        document = self.upload()
        page = f"/documents/{document.id}"
        self.browser("buyer").get(page, 404)
        self.assertNotIn("accounts.pdf", self.browser("buyer").get("/documents"))
        self.sign(self.buyer)
        self.browser("buyer").get(page)
        self.assertIn("accounts.pdf", self.browser("buyer").get("/documents"))
        self.assertEqual([entry.action for entry in DocumentLog.for_owner(self.sarah.id)],
                         ["viewed", "denied", "uploaded"])

    def test_the_seller_chooses_people(self):
        priya = self.person("consultant")
        self.sign(self.buyer)
        self.sign(priya)
        document = self.upload(audience="private")
        page = f"/documents/{document.id}"
        self.browser("buyer").get(page, 404)
        self.browser("sarah").post(f"{page}/access", audience="people", people=[str(self.buyer.id)])
        self.browser("buyer").get(page)
        self.browser("consultant").get(page, 404)
        self.assertEqual(Notification.unread_count(self.buyer.id), 1)
        self.assertEqual(Notification.unread_count(priya.id), 0)

    def test_someone_without_a_signature_cannot_be_chosen(self):
        document = self.upload(audience="private")
        self.browser("sarah").post(f"/documents/{document.id}/access", audience="people", people=[str(self.buyer.id)])
        self.browser("buyer").get(f"/documents/{document.id}", 404)

    def test_only_the_seller_manages_a_document(self):
        document = self.upload()
        self.sign(self.buyer)
        for who in ("buyer", "admin", "seller"):
            self.browser(who).post(f"/documents/{document.id}/access", 404, audience="private")
            self.browser(who).post(f"/documents/{document.id}/delete", 404)
        self.browser("seller").get(f"/documents/{document.id}", 404)
        self.browser().get(f"/documents/{document.id}", 302)
        self.browser("sarah").post(f"/documents/{document.id}/delete", 400, token=False)
        self.browser("sarah").post(f"/documents/{document.id}/delete")
        self.assertIsNone(Document.find_by_id(document.id))
        self.assertEqual(DocumentLog.for_owner(self.sarah.id)[0].action, "deleted")

    def test_files_that_are_refused(self):
        for name, data in (("accounts.exe", b"MZ"), ("accounts", PDF), ("accounts.pdf", b"<html>"), ("a.pdf", b""),
                           ("a.docx", package("other.xml")), ("a.docx", b"PK broken"), ("a.txt", b"a\0b"),
                           ("big.txt", b"a" * (Document.MAX_BYTES + 1)), ("huge.txt", b"a" * (Document.MAX_BYTES + 99999))):
            with self.subTest(name=name, size=len(data)):
                self.assertIsNone(self.upload(name=name, data=data))
        self.assertIsNone(self.upload(category="secret"))
        self.assertIsNone(self.upload(audience="everybody"))
        self.assertIsNone(self.upload(expect=404, listing_id="1000"))
        self.assertIsNone(self.upload("buyer", expect=404))

    def test_office_files_and_folder_names(self):
        document = self.upload(name="../../plan.docx", data=package("word/document.xml"))
        self.assertEqual(document.name, "plan.docx")
        self.assertFalse(document.can_preview)
        self.assertEqual(Document.clean_name("C:\\Users\\me\\plan.docx"), "plan.docx")

    def test_a_large_file_fits(self):
        data = b"%PDF-" + bytes(range(256)) * 20000
        document = self.upload(data=data)
        self.assertEqual(self.browser("sarah").client.get(f"/documents/{document.id}").data, data)

    def test_a_changed_file_is_not_opened(self):
        document = self.upload()
        self.db.execute("UPDATE documents SET content = CONCAT(content, 'x') WHERE id = %s", (document.id,))
        self.browser("sarah").get(f"/documents/{document.id}", 302)
        self.assertIn("damaged", self.browser("sarah").client.get(f"/documents/{document.id}", follow_redirects=True).text)

    def test_another_key_does_not_open_it(self):
        document = self.upload()
        with self.assertRaises(Exception):
            document.content(FileVault("another key"))


if __name__ == "__main__":
    unittest.main()
