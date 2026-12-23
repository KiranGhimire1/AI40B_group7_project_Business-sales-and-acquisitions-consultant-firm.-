from models.base_model import BaseModel

ACTION_LABELS = {
    "login": "Signed in",
    "logout": "Signed out",
    "profile_update": "Updated profile",
    "password_change": "Changed password",
    "register": "Created account",
}


class ActivityLog(BaseModel):
    """One row per account event (US-30 sign-out tracking and profile changes)."""

    TABLE = "activity_log"

    def __init__(self, record_id=None, user_id=None, action="", ip_address=None, created_at=None):
        super().__init__(record_id)
        self._user_id = user_id
        self._action = action
        self._ip_address = ip_address
        self._created_at = created_at

    @property
    def label(self):
        return ACTION_LABELS.get(self._action, self._action)

    @property
    def action(self):
        return self._action

    @property
    def ip_address(self):
        return self._ip_address or "-"

    @property
    def created_at(self):
        return self._created_at

    def to_dict(self):
        return {"action": self._action, "label": self.label,
                "ip": self.ip_address, "at": self._created_at.isoformat()}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["user_id"], row["action"], row["ip_address"], row["created_at"])

    @classmethod
    def record(cls, user_id, action, ip_address=None):
        cls._db().execute(
            "INSERT INTO activity_log (user_id, action, ip_address) VALUES (%s, %s, %s)",
            (user_id, action, ip_address),
        )

    @classmethod
    def recent_for(cls, user_id, limit=25):
        rows = cls._db().fetch_all(
            "SELECT * FROM activity_log WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT %s",
            (user_id, limit),
        )
        return [cls.from_row(r) for r in rows]

    @classmethod
    def login_count(cls, user_id):
        row = cls._db().fetch_one(
            "SELECT COUNT(*) AS total FROM activity_log WHERE user_id = %s AND action = 'login'",
            (user_id,),
        )
        return row["total"]

    @classmethod
    def last_login_before_now(cls, user_id):
        """Second most recent sign-in = the previous visit (the newest is the current session)."""
        row = cls._db().fetch_one(
            "SELECT created_at FROM activity_log WHERE user_id = %s AND action = 'login' "
            "ORDER BY created_at DESC, id DESC LIMIT 1 OFFSET 1",
            (user_id,),
        )
        return row["created_at"] if row else None
