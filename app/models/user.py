"""
============================================================
  OOP Concept: ENCAPSULATION & INHERITANCE (User Model)
============================================================
  - User INHERITS find_by_id, find_all, etc. from BaseModel.
  - The password is a PRIVATE attribute (__password): outside
    code can only use set_password() and check_password().
  - One User object = one row of the users table.
============================================================
"""

from werkzeug.security import generate_password_hash, check_password_hash
from app.models.base_model import BaseModel
from app.models.database import Database


class User(BaseModel):
    """A single user of the app. Inherits find_by_id, find_all, etc."""

    @property
    def table(self):
        """Tell BaseModel which table to use (overrides the abstract one)."""
        return "users"

    def __init__(self, name=None, email=None, password=None, role="buyer"):
        """Create a User object."""
        self.id = None
        self.name = name
        self.email = email
        self.__password = None  # Private attribute!
        self.role = role

        # Profile details
        self.company = ""
        self.phone = ""
        self.location = ""
        self.industry = ""
        self.bio = ""
        self.avatar = ""

        # An email change that still waits for verification
        self.pending_email = None
        self.pending_email_token = None
        self.pending_email_expires = None

        # Notification preferences
        self.notify_offers = True
        self.notify_deals = True
        self.notify_marketing = False
        self.created_at = None

        # Hash the password if one was provided
        if password:
            self.set_password(password)

    # ---------------------------------------------------------- password
    def set_password(self, plain_password):
        """Hash and store the password. The only way to set it."""
        self.__password = generate_password_hash(plain_password)

    def check_password(self, plain_password):
        """Check if the given password matches the stored hash."""
        if self.__password is None:
            return False
        return check_password_hash(self.__password, plain_password)

    # ---------------------------------------------------------- load / create
    def __fill(self, row):
        """Copy a database row into this object."""
        self.id = row["id"]
        self.name = row["name"]
        self.email = row["email"]
        self.__password = row["password"]
        self.role = row["role"]
        self.company = row["company"] or ""
        self.phone = row["phone"] or ""
        self.location = row["location"] or ""
        self.industry = row["industry"] or ""
        self.bio = row["bio"] or ""
        self.avatar = row["avatar"] or ""
        self.pending_email = row["pending_email"]
        self.pending_email_token = row["pending_email_token"]
        self.pending_email_expires = row["pending_email_expires"]
        self.notify_offers = bool(row["notify_offers"])
        self.notify_deals = bool(row["notify_deals"])
        self.notify_marketing = bool(row["notify_marketing"])
        self.created_at = row["created_at"]

    def load_by_email(self, email):
        """Fill this object from the database. Returns True if the user exists."""
        row = self.find_by("email", email)
        if row is None:
            return False
        self.__fill(row)
        return True

    def load_by_id(self, user_id):
        """Fill this object from the database. Returns True if the user exists."""
        row = self.find_by_id(user_id)
        if row is None:
            return False
        self.__fill(row)
        return True

    def email_exists(self):
        """Is this object's email already registered?"""
        return self.find_by("email", self.email) is not None

    def email_taken_by_someone_else(self, email):
        """Does another user already use this email?"""
        row = self._fetch_one("SELECT id FROM users WHERE email = %s AND id <> %s", (email, self.id))
        return row is not None

    def initials(self):
        """'Ann Lee' -> 'AL' (shown when there is no photo)."""
        return "".join(part[0] for part in self.name.split()[:2]).upper()

    def save(self):
        """INSERT this user into the database (register)."""
        db = Database()
        db.execute(
            "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
            (self.name, self.email, self.__password, self.role),
        )
        db.close()

    # ---------------------------------------------------------- profile management
    def save_profile(self):
        """UPDATE the personal and company details (not the email, not the password)."""
        self._execute(
            "UPDATE users SET name = %s, company = %s, phone = %s, location = %s, industry = %s, bio = %s, "
            "updated_at = %s WHERE id = %s",
            (self.name, self.company, self.phone, self.location, self.industry, self.bio, self.now(), self.id),
        )

    def start_email_change(self, new_email, token, expires):
        """Remember the new email; it only becomes the login email after the link is opened."""
        self.pending_email, self.pending_email_token, self.pending_email_expires = new_email, token, expires
        self._execute(
            "UPDATE users SET pending_email = %s, pending_email_token = %s, pending_email_expires = %s WHERE id = %s",
            (new_email, token, expires, self.id),
        )

    def cancel_email_change(self):
        self.pending_email = self.pending_email_token = self.pending_email_expires = None
        self._execute(
            "UPDATE users SET pending_email = NULL, pending_email_token = NULL, pending_email_expires = NULL "
            "WHERE id = %s", (self.id,))

    def confirm_email_change(self):
        """The link was opened: the pending email becomes the real email."""
        self.email = self.pending_email
        self._execute(
            "UPDATE users SET email = %s, pending_email = NULL, pending_email_token = NULL, "
            "pending_email_expires = NULL, updated_at = %s WHERE id = %s",
            (self.email, self.now(), self.id),
        )
        self.pending_email = self.pending_email_token = self.pending_email_expires = None

    def set_avatar(self, filename):
        self.avatar = filename
        self._execute("UPDATE users SET avatar = %s, updated_at = %s WHERE id = %s", (filename, self.now(), self.id))

    def save_notifications(self):
        self._execute(
            "UPDATE users SET notify_offers = %s, notify_deals = %s, notify_marketing = %s, updated_at = %s WHERE id = %s",
            (int(self.notify_offers), int(self.notify_deals), int(self.notify_marketing), self.now(), self.id),
        )

    def update_password(self, plain_password):
        """Hash a new password and save it."""
        self.set_password(plain_password)
        self._execute("UPDATE users SET password = %s, updated_at = %s WHERE id = %s",
                      (self.__password, self.now(), self.id))
