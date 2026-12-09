from werkzeug.security import generate_password_hash, check_password_hash
from app.models.base_model import BaseModel
from app.models.database import Database


class User(BaseModel):
    """A single user of the app. Inherits find_by_id, find_all, etc."""

    @property
    def table(self):
        """Tell BaseModel which table to use (overrides the abstract one)."""
        return "users"

    def __init__(self, name=None, email=None, password=None, role="user"):
        """Create a User object."""
        self.id = None
        self.name = name
        self.email = email
        self.__password = None  # Private attribute!
        self.role = role

        # Hash the password if one was provided
        if password:
            self.set_password(password)

    def set_password(self, plain_password):
        """Hash and store the password. The only way to set it."""
        self.__password = generate_password_hash(plain_password)

    def check_password(self, plain_password):
        """Check if the given password matches the stored hash."""
        if self.__password is None:
            return False
        return check_password_hash(self.__password, plain_password)

    def load_by_email(self, email):
        """Fill this object from the database. Returns True if the user exists."""
        row = self.find_by("email", email)
        if row is None:
            return False
        self.id = row["id"]
        self.name = row["name"]
        self.email = row["email"]
        self.__password = row["password"]
        self.role = row["role"]
        return True

    def email_exists(self):
        """Is this object's email already registered?"""
        return self.find_by("email", self.email) is not None

    def save(self):
        """INSERT this user into the database (register)."""
        db = Database()
        db.execute(
            "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
            (self.name, self.email, self.__password, self.role),
        )
        db.close()
