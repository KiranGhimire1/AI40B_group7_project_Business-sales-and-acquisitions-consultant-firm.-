import hashlib
import secrets
from datetime import datetime, timedelta

from app.models.base_model import BaseModel


class PasswordReset(BaseModel):
    """A link that lets somebody choose a new password. It works once, for 30 minutes."""

    TABLE = "password_resets"
    MINUTES = 30

    def __init__(self, record_id=None, user_id=None):
        super().__init__(record_id)
        self._user_id = user_id

    user_id = property(lambda self: self._user_id)

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["user_id"])

    def to_dict(self):
        return {"id": self._id, "user_id": self._user_id}

    @staticmethod
    def _hash(token):
        return hashlib.sha256(token.encode()).hexdigest()

    @classmethod
    def create_for(cls, user_id):
        """Returns the secret for the link. Earlier links of this person stop working."""
        token = secrets.token_urlsafe(32)
        with cls._db().transaction() as cur:
            cur.execute("DELETE FROM password_resets WHERE user_id = %s", (user_id,))
            cur.execute("INSERT INTO password_resets (user_id, token_hash, expires_at) VALUES (%s, %s, %s)",
                        (user_id, cls._hash(token), datetime.now() + timedelta(minutes=cls.MINUTES)))
        return token

    @classmethod
    def find_valid(cls, token):
        row = cls._db().fetch_one(
            "SELECT * FROM password_resets WHERE token_hash = %s AND used_at IS NULL AND expires_at > %s",
            (cls._hash(token), datetime.now()))
        return cls.from_row(row) if row else None

    def use(self):
        """Marks the link as used. False when somebody was faster, so a link never works twice."""
        _, changed = self._db().execute(
            "UPDATE password_resets SET used_at = %s WHERE id = %s AND used_at IS NULL", (datetime.now(), self._id))
        return changed == 1
