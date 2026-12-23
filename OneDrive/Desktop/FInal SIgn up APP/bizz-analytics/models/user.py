import mysql.connector
from mysql.connector import errorcode

from models.base_model import BaseModel
from utils.security import PasswordHasher


class EmailAlreadyUsed(Exception):
    pass


class User(BaseModel):
    """An account. The password hash is private and only reachable through methods."""

    TABLE = "users"
    EDITABLE_FIELDS = ("full_name", "phone", "company", "job_title", "bio")

    def __init__(self, record_id=None, full_name="", email="", password_hash="",
                 phone=None, company=None, job_title=None, bio=None,
                 created_at=None, updated_at=None):
        super().__init__(record_id)
        self._full_name = full_name
        self._email = email
        self.__password_hash = password_hash
        self._phone = phone
        self._company = company
        self._job_title = job_title
        self._bio = bio
        self._created_at = created_at
        self._updated_at = updated_at

    # ---------- read-only properties ----------
    @property
    def full_name(self):
        return self._full_name

    @property
    def first_name(self):
        return self._full_name.split(" ")[0] if self._full_name else ""

    @property
    def initials(self):
        parts = [p for p in self._full_name.split() if p]
        return "".join(p[0] for p in parts[:2]).upper() or "?"

    @property
    def email(self):
        return self._email

    @property
    def phone(self):
        return self._phone or ""

    @property
    def company(self):
        return self._company or ""

    @property
    def job_title(self):
        return self._job_title or ""

    @property
    def bio(self):
        return self._bio or ""

    @property
    def created_at(self):
        return self._created_at

    @property
    def completeness(self):
        """Percent of profile fields that are filled in."""
        fields = [self._full_name, self._email, self._phone, self._company, self._job_title, self._bio]
        return round(100 * sum(1 for f in fields if f) / len(fields))

    # ---------- behaviour ----------
    def verify_password(self, plain_password):
        return PasswordHasher.verify(self.__password_hash, plain_password)

    def update_profile(self, data):
        values = [data.get(field, "").strip() or None for field in self.EDITABLE_FIELDS]
        values[0] = data.get("full_name", "").strip()  # full_name is required
        self._db().execute(
            "UPDATE users SET full_name=%s, phone=%s, company=%s, job_title=%s, bio=%s WHERE id=%s",
            (*values, self._id),
        )
        (self._full_name, self._phone, self._company, self._job_title, self._bio) = values

    def change_password(self, new_password):
        new_hash = PasswordHasher.hash(new_password)
        self._db().execute("UPDATE users SET password_hash=%s WHERE id=%s", (new_hash, self._id))
        self.__password_hash = new_hash

    def to_dict(self):
        return {
            "id": self._id,
            "full_name": self._full_name,
            "email": self._email,
            "phone": self.phone,
            "company": self.company,
            "job_title": self.job_title,
            "bio": self.bio,
            "initials": self.initials,
            "completeness": self.completeness,
        }

    # ---------- construction / lookup ----------
    @classmethod
    def from_row(cls, row):
        return cls(
            record_id=row["id"], full_name=row["full_name"], email=row["email"],
            password_hash=row["password_hash"], phone=row["phone"], company=row["company"],
            job_title=row["job_title"], bio=row["bio"],
            created_at=row["created_at"], updated_at=row["updated_at"],
        )

    @classmethod
    def find_by_email(cls, email):
        row = cls._db().fetch_one("SELECT * FROM users WHERE email = %s", (email.strip().lower(),))
        return cls.from_row(row) if row else None

    @classmethod
    def create(cls, full_name, email, plain_password):
        email = email.strip().lower()
        try:
            new_id, _ = cls._db().execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (%s, %s, %s)",
                (full_name.strip(), email, PasswordHasher.hash(plain_password)),
            )
        except mysql.connector.IntegrityError as err:
            if err.errno == errorcode.ER_DUP_ENTRY:
                raise EmailAlreadyUsed(email) from err
            raise
        return cls.find_by_id(new_id)
