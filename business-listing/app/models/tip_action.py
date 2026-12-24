from app.models.base_model import BaseModel


class TipAction(BaseModel):
    """Remembers which deal fixes a user has applied on the dashboard."""

    TABLE = "tip_actions"

    def __init__(self, record_id=None, user_id=None, tip_code="", applied_at=None):
        super().__init__(record_id)
        self._user_id = user_id
        self._tip_code = tip_code
        self._applied_at = applied_at

    def to_dict(self):
        return {"tip_code": self._tip_code, "applied_at": self._applied_at.isoformat()}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["user_id"], row["tip_code"], row["applied_at"])

    @classmethod
    def applied_codes(cls, user_id):
        rows = cls._db().fetch_all("SELECT tip_code FROM tip_actions WHERE user_id = %s", (user_id,))
        return {r["tip_code"] for r in rows}

    @classmethod
    def toggle(cls, user_id, tip_code):
        """Apply, or undo if already applied. Returns True when now applied."""
        _, removed = cls._db().execute(
            "DELETE FROM tip_actions WHERE user_id = %s AND tip_code = %s", (user_id, tip_code))
        if removed:
            return False
        cls._db().execute("INSERT INTO tip_actions (user_id, tip_code) VALUES (%s, %s)", (user_id, tip_code))
        return True
