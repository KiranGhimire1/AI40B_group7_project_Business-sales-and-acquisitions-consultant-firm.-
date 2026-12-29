from app.models.base_model import BaseModel
from app.models.listing import Listing


class WatchlistItem(BaseModel):
    """A listing a user has saved. Table has a composite key (user_id, listing_id) plus its own id."""

    TABLE = "watchlist"

    def __init__(self, record_id=None, user_id=None, listing_id=None, created_at=None):
        super().__init__(record_id)
        self._user_id = user_id
        self._listing_id = listing_id
        self._created_at = created_at

    def to_dict(self):
        return {"user_id": self._user_id, "listing_id": self._listing_id}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["user_id"], row["listing_id"], row["created_at"])

    @classmethod
    def toggle(cls, user_id, listing_id):
        """Save or un-save. Returns True if the listing is now on the watchlist."""
        _, removed = cls._db().execute(
            "DELETE FROM watchlist WHERE user_id = %s AND listing_id = %s", (user_id, listing_id))
        if removed:
            return False
        cls._db().execute(
            "INSERT INTO watchlist (user_id, listing_id) VALUES (%s, %s)", (user_id, listing_id))
        return True

    @classmethod
    def listing_ids_for(cls, user_id):
        rows = cls._db().fetch_all(
            "SELECT w.listing_id FROM watchlist w JOIN listings l ON l.id = w.listing_id "
            "WHERE w.user_id = %s AND (l.status <> 'draft' AND l.verification = 'approved' OR l.seller_id = w.user_id)", (user_id,))
        return {r["listing_id"] for r in rows}

    @classmethod
    def listings_for(cls, user_id):
        rows = cls._db().fetch_all(
            "SELECT v.* FROM watchlist w JOIN v_listing_cards v ON v.id = w.listing_id "
            "WHERE w.user_id = %s AND (v.status <> 'draft' AND v.verification = 'approved' OR v.seller_id = w.user_id) "
            "ORDER BY w.created_at DESC", (user_id,))
        return [Listing.from_row(r) for r in rows]
