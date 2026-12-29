from app.models.base_model import BaseModel


class ActivityLog(BaseModel):
    """One row per account event: sign-ins, listing changes, inquiries, business updates."""

    TABLE = "activity_log"
    LABELS = {
        "login": "Signed in",
        "login_failed": "Wrong password entered",
        "logout": "Signed out",
        "register": "Created account",
        "profile_update": "Updated profile",
        "password_change": "Changed password",
        "password_reset": "Reset password with a link",
        "listing_create": "Created a listing",
        "listing_update": "Edited a listing",
        "listing_delete": "Deleted a listing",
        "inquiry_sent": "Sent an inquiry",
        "user_suspend": "Suspended an account",
        "user_activate": "Opened an account again",
        "listing_approve": "Approved a listing",
        "listing_reject": "Rejected a listing",
        "offer_made": "Made an offer",
        "deal_moved": "Moved a deal",
        "payment_made": "Made a test payment",
        "nda_signed": "Signed an NDA",
        "document_upload": "Uploaded a document",
        "document_delete": "Deleted a document",
        "business_update": "Updated business data",
        "tip_applied": "Applied a deal fix",
    }

    def __init__(self, record_id=None, user_id=None, action="", detail=None, ip_address=None, created_at=None):
        super().__init__(record_id)
        self._user_id = user_id
        self._action = action
        self._detail = detail
        self._ip_address = ip_address
        self._created_at = created_at

    @property
    def label(self):
        return self.LABELS.get(self._action, self._action)

    @property
    def action(self):
        return self._action

    @property
    def detail(self):
        return self._detail or ""

    @property
    def ip_address(self):
        return self._ip_address or "-"

    @property
    def created_at(self):
        return self._created_at

    def to_dict(self):
        return {"action": self._action, "label": self.label, "detail": self.detail,
                "ip": self.ip_address, "at": self._created_at.isoformat()}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["user_id"], row["action"], row["detail"], row["ip_address"], row["created_at"])

    @classmethod
    def record(cls, user_id, action, ip_address=None, detail=None):
        cls._db().execute(
            "INSERT INTO activity_log (user_id, action, detail, ip_address) VALUES (%s, %s, %s, %s)",
            (user_id, action, (detail or "")[:150] or None, ip_address),
        )

    @classmethod
    def recent_for(cls, user_id, limit=30):
        rows = cls._db().fetch_all(
            "SELECT * FROM activity_log WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT %s",
            (user_id, limit),
        )
        return [cls.from_row(r) for r in rows]
