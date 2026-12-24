import mysql.connector
from mysql.connector import errorcode

from app.models.base_model import BaseModel
from app.models.utils.security import PasswordHasher


class EmailAlreadyUsed(Exception):
    pass


class User(BaseModel):
    """An account. The password hash is private (name-mangled) and only reachable through methods."""

    TABLE = "users"
    ROLES = {"seller": "Seller", "buyer": "Buyer", "consultant": "Consultant"}

    def __init__(self, record_id=None, full_name="", email="", password_hash="", role="buyer",
                 phone=None, company=None, job_title=None, bio=None,
                 created_at=None, updated_at=None):
        super().__init__(record_id)
        self._full_name = full_name
        self._email = email
        self.__password_hash = password_hash
        self._role = role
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
    def role(self):
        return self._role

    @property
    def role_label(self):
        return self.ROLES.get(self._role, self._role.title())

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
        fields = [self._full_name, self._email, self._phone, self._company, self._job_title, self._bio]
        return round(100 * sum(1 for f in fields if f) / len(fields))

    @property
    def login_stamp(self):
        """Kept in the login cookie. A new password changes it, which signs out other devices."""
        return PasswordHasher.stamp(self.__password_hash)

    # ---------- behaviour ----------
    def verify_password(self, plain_password):
        return PasswordHasher.verify(self.__password_hash, plain_password)

    def update_profile(self, data):
        clean = lambda key: (str(data.get(key, "")).strip() or None)  # noqa: E731
        full_name = str(data.get("full_name", "")).strip()
        role = data.get("role", self._role)
        phone, company, job_title, bio = clean("phone"), clean("company"), clean("job_title"), clean("bio")
        self._db().execute(
            "UPDATE users SET full_name=%s, role=%s, phone=%s, company=%s, job_title=%s, bio=%s "
            "WHERE id=%s",
            (full_name, role, phone, company, job_title, bio, self._id),
        )
        self._full_name, self._role = full_name, role
        self._phone, self._company, self._job_title, self._bio = phone, company, job_title, bio

    def change_password(self, new_password):
        new_hash = PasswordHasher.hash(new_password)
        self._db().execute("UPDATE users SET password_hash=%s WHERE id=%s", (new_hash, self._id))
        self.__password_hash = new_hash

    def to_dict(self):
        return {
            "id": self._id, "full_name": self._full_name, "email": self._email,
            "role": self._role, "role_label": self.role_label,
            "phone": self.phone, "company": self.company, "job_title": self.job_title,
            "bio": self.bio, "initials": self.initials, "completeness": self.completeness,
        }

    # ---------- construction / lookup ----------
    @classmethod
    def from_row(cls, row):
        return cls(
            record_id=row["id"], full_name=row["full_name"], email=row["email"],
            password_hash=row["password_hash"], role=row["role"], phone=row["phone"],
            company=row["company"], job_title=row["job_title"], bio=row["bio"],
            created_at=row["created_at"], updated_at=row["updated_at"],
        )

    @classmethod
    def find_by_email(cls, email):
        row = cls._db().fetch_one("SELECT * FROM users WHERE email = %s", (email.strip().lower(),))
        return cls.from_row(row) if row else None

    @classmethod
    def create(cls, full_name, email, plain_password, role="buyer"):
        email = email.strip().lower()
        try:
            new_id, _ = cls._db().execute(
                "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                (full_name.strip(), email, PasswordHasher.hash(plain_password), role),
            )
        except mysql.connector.IntegrityError as err:
            if err.errno == errorcode.ER_DUP_ENTRY:
                raise EmailAlreadyUsed(email) from err
            raise
        return cls.find_by_id(new_id)
