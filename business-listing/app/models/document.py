import io
import zipfile

from app.models.record import Record


class Document(Record):
    """A private file of a listing. Buyers need a signed NDA, and the seller decides who else may open it."""

    TABLE = "documents"
    MAX_BYTES = 5 * 1024 * 1024
    CATEGORIES = {"financial": "Financial", "tax": "Tax", "legal": "Legal", "operations": "Operations", "other": "Other"}
    AUDIENCES = {"nda": "Everyone who signed the NDA", "people": "Only the people I choose", "private": "Only me"}
    # ending: (type, first bytes, can be shown in the browser)
    TYPES = {
        "pdf": ("application/pdf", b"%PDF-", True),
        "png": ("image/png", b"\x89PNG\r\n\x1a\n", True),
        "jpg": ("image/jpeg", b"\xff\xd8\xff", True),
        "jpeg": ("image/jpeg", b"\xff\xd8\xff", True),
        "txt": ("text/plain", b"", True),
        "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"PK", False),
        "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", b"PK", False),
    }
    INSIDE = {"docx": "word/document.xml", "xlsx": "xl/workbook.xml"}
    # Never the content: it is large and stays locked until somebody opens it.
    SELECT = ("SELECT d.id, d.listing_id, d.name, d.category, d.audience, d.size, d.created_at, l.title, l.seller_id, "
              "s.full_name AS seller_name FROM documents d JOIN listings l ON l.id = d.listing_id "
              "JOIN users s ON s.id = l.seller_id ")
    # Two times the id of the person: signed the NDA, and is meant to see it.
    MAY_OPEN = ("EXISTS (SELECT 1 FROM nda_signatures n WHERE n.listing_id = d.listing_id AND n.user_id = %s) "
                "AND (d.audience = 'nda' OR (d.audience = 'people' AND EXISTS "
                "(SELECT 1 FROM document_people p WHERE p.document_id = d.id AND p.user_id = %s)))")

    # ---------- reading ----------
    @property
    def ending(self):
        return self.name.rsplit(".", 1)[-1].lower()

    @property
    def mime(self):
        return self.TYPES[self.ending][0]

    @property
    def can_preview(self):
        return self.TYPES[self.ending][2]

    @property
    def size_label(self):
        return f"{self.size / 1048576:.1f} MB" if self.size >= 1048576 else f"{max(self.size // 1024, 1)} KB"

    @property
    def category_label(self):
        return self.CATEGORIES[self.category]

    @property
    def audience_label(self):
        return self.AUDIENCES[self.audience]

    @classmethod
    def find_by_id(cls, document_id):
        return cls._one(cls.SELECT + "WHERE d.id = %s", (document_id,))

    @classmethod
    def of_seller(cls, seller_id):
        return cls._all(cls.SELECT + "WHERE l.seller_id = %s ORDER BY d.id DESC", (seller_id,))

    @classmethod
    def shared_with(cls, user_id):
        return cls._all(cls.SELECT + f"WHERE {cls.MAY_OPEN} ORDER BY d.id DESC", (user_id, user_id))

    def can_be_opened_by(self, user_id):
        return user_id == self.seller_id or bool(self._db().fetch_value(
            f"SELECT COUNT(*) FROM documents d WHERE d.id = %s AND {self.MAY_OPEN}", (self.id, user_id, user_id), 0))

    def readers(self):
        """Everybody who may open it, apart from the seller."""
        rows = self._db().fetch_all(
            "SELECT n.user_id FROM nda_signatures n JOIN documents d ON d.listing_id = n.listing_id WHERE d.id = %s "
            "AND (d.audience = 'nda' OR (d.audience = 'people' AND n.user_id IN "
            "(SELECT user_id FROM document_people WHERE document_id = d.id)))", (self.id,))
        return {row["user_id"] for row in rows}

    @classmethod
    def chosen_people(cls, seller_id):
        """{document id: {user ids}} for all documents of a seller."""
        chosen = {}
        for row in cls._db().fetch_all(
                "SELECT p.document_id, p.user_id FROM document_people p JOIN documents d ON d.id = p.document_id "
                "JOIN listings l ON l.id = d.listing_id WHERE l.seller_id = %s", (seller_id,)):
            chosen.setdefault(row["document_id"], set()).add(row["user_id"])
        return chosen

    # ---------- checking an upload ----------
    @classmethod
    def clean_name(cls, name):
        """The bare file name: no folders and no invisible characters."""
        name = str(name or "").replace("\\", "/").rsplit("/", 1)[-1]
        return "".join(letter for letter in name if letter.isprintable()).strip()[-150:]

    @classmethod
    def problem_with(cls, name, data):
        """A message, or None when the file is accepted. The content has to match the ending."""
        ending = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if not name or not data:
            return "Choose a file that is not empty."
        if len(data) > cls.MAX_BYTES:
            return "The file is too large. The limit is 5 MB."
        if ending not in cls.TYPES:
            return "Use a PDF, DOCX, XLSX, PNG, JPG or TXT file."
        if not data.startswith(cls.TYPES[ending][1]) or not cls.__content_fits(ending, data):
            return "The content of this file does not match its name."
        return None

    @classmethod
    def __content_fits(cls, ending, data):
        if ending == "txt":
            return b"\0" not in data
        if ending in cls.INSIDE:
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as package:
                    return cls.INSIDE[ending] in package.namelist()
            except zipfile.BadZipFile:
                return False
        return True

    # ---------- changing ----------
    @classmethod
    def add(cls, vault, listing_id, name, category, audience, data):
        with cls._db().transaction() as cur:
            iv, seal, locked = vault.lock(cur, data)
            cur.execute("INSERT INTO documents (listing_id, name, category, audience, size, iv, seal, content) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                        (listing_id, name, category, audience, len(data), iv, seal, locked))
            new_id = cur.lastrowid
        return cls.find_by_id(new_id)

    def content(self, vault):
        with self._db().transaction() as cur:
            cur.execute("SELECT iv, seal, content FROM documents WHERE id = %s", (self.id,))
            row = cur.fetchone()
            return vault.open(cur, row["iv"], row["seal"], row["content"])

    def set_audience(self, audience, people):
        """people only counts for the audience 'people'. Only signers can be chosen."""
        with self._db().transaction() as cur:
            cur.execute("UPDATE documents SET audience = %s WHERE id = %s", (audience, self.id))
            cur.execute("DELETE FROM document_people WHERE document_id = %s", (self.id,))
            if audience == "people":
                for user_id in people:
                    cur.execute("INSERT INTO document_people (document_id, user_id) SELECT %s, user_id "
                                "FROM nda_signatures WHERE listing_id = %s AND user_id = %s",
                                (self.id, self.listing_id, user_id))

    def delete(self):
        self._db().execute("DELETE FROM documents WHERE id = %s", (self.id,))
