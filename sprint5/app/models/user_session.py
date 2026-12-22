"""
============================================================
  OOP Concept: ENCAPSULATION (User Session Model)
============================================================
  - A login is kept on the SERVER (table user_sessions).
  - The browser only holds a random token. The table keeps a
    HASH of it (private method __hash_token).
  - Deleting the row means that token can never be used again:
    this is what makes Logout real.
============================================================
"""

import hashlib
import secrets
from datetime import timedelta

from app.models.base_model import BaseModel


class UserSession(BaseModel):
    """One row per signed-in browser."""

    HOURS = 8   # a login lasts 8 hours

    @property
    def table(self):
        return "user_sessions"

    @staticmethod
    def __hash_token(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def create(self, user_id):
        """Start a session for a user. Returns the token to keep in the browser."""
        token = secrets.token_urlsafe(32)
        self._execute(
            f"INSERT INTO {self.table} (token_hash, user_id, created_at, expires_at) VALUES (%s, %s, %s, %s)",
            (self.__hash_token(token), user_id, self.now(), self.now() + timedelta(hours=self.HOURS)),
        )
        return token

    def find_user(self, token):
        """The user (id, name, email, role, avatar) who owns this token, or None."""
        if not token:
            return None
        row = self._fetch_one(
            "SELECT s.id AS session_id, s.expires_at, u.id, u.name, u.email, u.role, u.avatar "
            f"FROM {self.table} s JOIN users u ON u.id = s.user_id WHERE s.token_hash = %s",
            (self.__hash_token(token),),
        )
        if row is None:
            return None
        if row["expires_at"] < self.now():
            self.delete_by_id(row["session_id"])      # expired: remove the dead row
            return None
        return row

    def destroy(self, token):
        """Log out one browser."""
        self._execute(f"DELETE FROM {self.table} WHERE token_hash = %s", (self.__hash_token(token),))

    def destroy_all(self, user_id):
        """Log the user out on every device."""
        self._execute(f"DELETE FROM {self.table} WHERE user_id = %s", (user_id,))
