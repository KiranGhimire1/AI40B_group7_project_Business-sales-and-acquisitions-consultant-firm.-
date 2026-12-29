from app.models.base_model import BaseModel
from app.models.category import Category
from app.models.utils.formatting import Money
from app.models.utils.validators import Validator


class Listing(BaseModel):
    """A business for sale. Reads come from the MySQL view v_listing_cards (listing + category + seller)."""

    TABLE = "listings"
    VIEW = "v_listing_cards"
    PUBLIC = "verification = 'approved' AND seller_active = 1"  # what buyers may see
    CHECKS = {"pending": "Waiting for approval", "approved": "Verified", "rejected": "Not approved"}
    STATUSES = {"draft": "Draft", "active": "Active", "under_offer": "Under offer", "sold": "Sold"}
    SORTS = {
        "newest": "created_at DESC, id DESC",
        "price_low": "asking_price ASC, id DESC",
        "price_high": "asking_price DESC, id DESC",
        "revenue": "annual_revenue DESC, id DESC",
        "margin": "ebitda_margin DESC, id DESC",
        "popular": "views DESC, id DESC",
    }
    EDITABLE = ("title", "category_id", "location", "summary", "description", "asking_price",
                "annual_revenue", "ebitda", "employees", "year_established", "status")

    def __init__(self, record_id=None, seller_id=None, category_id=None, title="", location="",
                 summary="", description="", asking_price=0.0, annual_revenue=0.0, ebitda=0.0,
                 employees=0, year_established=None, status="active", views=0, ebitda_margin=None,
                 created_at=None, updated_at=None, category_name="", seller_name="", seller_email="",
                 watchers=0, verification="approved", reject_reason=None):
        super().__init__(record_id)
        self._seller_id = seller_id
        self._category_id = category_id
        self._title = title
        self._location = location
        self._summary = summary
        self._description = description
        self._asking_price = asking_price
        self._annual_revenue = annual_revenue
        self._ebitda = ebitda
        self._employees = employees
        self._year_established = year_established
        self._status = status
        self._views = views
        self._ebitda_margin = ebitda_margin
        self._created_at = created_at
        self._updated_at = updated_at
        self._category_name = category_name
        self._seller_name = seller_name
        self._seller_email = seller_email
        self._watchers = watchers
        self._verification = verification
        self._reject_reason = reject_reason

    # ---------- properties ----------
    seller_id = property(lambda self: self._seller_id)
    category_id = property(lambda self: self._category_id)
    title = property(lambda self: self._title)
    location = property(lambda self: self._location)
    summary = property(lambda self: self._summary)
    description = property(lambda self: self._description or "")
    asking_price = property(lambda self: self._asking_price)
    annual_revenue = property(lambda self: self._annual_revenue)
    ebitda = property(lambda self: self._ebitda)
    employees = property(lambda self: self._employees)
    year_established = property(lambda self: self._year_established)
    status = property(lambda self: self._status)
    views = property(lambda self: self._views)
    created_at = property(lambda self: self._created_at)
    category_name = property(lambda self: self._category_name)
    seller_name = property(lambda self: self._seller_name)
    seller_email = property(lambda self: self._seller_email)
    watchers = property(lambda self: self._watchers)
    verification = property(lambda self: self._verification)
    reject_reason = property(lambda self: self._reject_reason or "")
    check_label = property(lambda self: self.CHECKS[self._verification])

    @property
    def is_public(self):
        """Everybody may open it: it is not a draft and an administrator has approved it."""
        return self._status != "draft" and self._verification == "approved"

    @property
    def status_label(self):
        return self.STATUSES.get(self._status, self._status)

    @property
    def ebitda_margin(self):
        """Comes from the STORED generated column in MySQL."""
        return self._ebitda_margin

    @property
    def multiple(self):
        """Asking price divided by EBITDA (how buyers compare deals)."""
        return round(self._asking_price / self._ebitda, 1) if self._ebitda and self._ebitda > 0 else None

    @property
    def years_in_business(self):
        return (self._created_at.year - self._year_established) if self._year_established and self._created_at else None

    def is_owned_by(self, user):
        return user is not None and user.id == self._seller_id

    # ---------- behaviour ----------
    def update(self, data):
        values = self._clean(data)
        self._db().execute(
            "UPDATE listings SET title=%s, category_id=%s, location=%s, summary=%s, description=%s, "
            "asking_price=%s, annual_revenue=%s, ebitda=%s, employees=%s, year_established=%s, status=%s "
            "WHERE id=%s AND seller_id=%s",
            (*values, self._id, self._seller_id),
        )
        if self._verification != "pending" and self.__facts_changed(values):
            self.__set_check("pending")

    def __facts_changed(self, values):
        """Buyers rely on what was checked, so new facts need a new check. A new status does not."""
        before = (self._title, self._category_id, self._location, self._summary, self._description or None,
                  self._asking_price, self._annual_revenue, self._ebitda, self._employees, self._year_established)
        return before != values[:-1]

    def __set_check(self, decision, reason=None):
        self._db().execute(
            "UPDATE listings SET verification=%s, reject_reason=%s, "
            "verified_at=IF(%s = 'approved', NOW(), NULL) WHERE id=%s", (decision, reason, decision, self._id))
        self._verification, self._reject_reason = decision, reason

    def decide(self, admin_id, approve, reason=None):
        """An administrator approves or rejects the listing. The decision is kept in the log."""
        decision = "approved" if approve else "rejected"
        self.__set_check(decision, None if approve else reason)
        self._db().execute(
            "INSERT INTO verification_log (listing_id, admin_id, decision, reason) VALUES (%s, %s, %s, %s)",
            (self._id, admin_id, decision, None if approve else reason))

    def add_view(self):
        self._db().execute("UPDATE listings SET views = views + 1 WHERE id = %s", (self._id,))
        self._views += 1

    def to_dict(self):
        return {
            "id": self._id, "title": self._title, "category": self._category_name,
            "category_id": self._category_id, "location": self._location, "summary": self._summary,
            "asking_price": self._asking_price, "annual_revenue": self._annual_revenue,
            "ebitda": self._ebitda, "ebitda_margin": self._ebitda_margin, "multiple": self.multiple,
            "price_label": Money.short(self._asking_price), "status": self._status,
            "status_label": self.status_label, "views": self._views, "watchers": self._watchers,
        }

    # ---------- construction ----------
    @classmethod
    def from_row(cls, row):
        return cls(
            record_id=row["id"], seller_id=row["seller_id"], category_id=row["category_id"],
            title=row["title"], location=row["location"], summary=row["summary"],
            description=row["description"], asking_price=cls._num(row["asking_price"]),
            annual_revenue=cls._num(row["annual_revenue"]), ebitda=cls._num(row["ebitda"]),
            employees=row["employees"], year_established=row["year_established"],
            status=row["status"], views=row["views"],
            ebitda_margin=cls._num(row["ebitda_margin"], None),
            created_at=row["created_at"], updated_at=row["updated_at"],
            category_name=row.get("category_name", ""), seller_name=row.get("seller_name", ""),
            seller_email=row.get("seller_email", ""), watchers=int(row.get("watchers") or 0),
            verification=row.get("verification", "approved"), reject_reason=row.get("reject_reason"),
        )

    @staticmethod
    def _clean(data):
        """Validate and normalize listing data before database writes."""
        errors = Validator.listing(data, Category.ids())
        if errors:
            raise ValueError(f"Invalid listing data: {errors}")

        text = lambda k: str(data.get(k, "")).strip()  # noqa: E731
        return (
            text("title"), int(data["category_id"]), text("location"), text("summary"),
            text("description") or None,
            Validator.to_number(data.get("asking_price")),
            Validator.to_number(data.get("annual_revenue")),
            Validator.to_number(data.get("ebitda")),
            Validator.to_number(data.get("employees"), whole=True),
            Validator.to_number(data.get("year_established"), whole=True),
            data.get("status", "active"),
        )

    @classmethod
    def create(cls, seller_id, data):
        values = cls._clean(data)

        new_id, _ = cls._db().execute(
            "INSERT INTO listings (seller_id, title, category_id, location, summary, description, "
            "asking_price, annual_revenue, ebitda, employees, year_established, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (seller_id, *values),
        )
        return cls.find_by_id(new_id)

    # ---------- lookups (all read from the view) ----------
    @classmethod
    def find_by_id(cls, record_id):
        row = cls._db().fetch_one(f"SELECT * FROM {cls.VIEW} WHERE id = %s", (record_id,))
        return cls.from_row(row) if row else None

    @classmethod
    def search(cls, query="", category_id=None, sort="newest", page=1, per_page=9,
               min_price=None, max_price=None):
        """Public marketplace search. Returns (listings, total_matches)."""
        where, params = ["status IN ('active', 'under_offer')", cls.PUBLIC], []
        if query:
            where.append("(title LIKE %s OR summary LIKE %s OR location LIKE %s OR category_name LIKE %s)")
            like = f"%{query}%"
            params += [like, like, like, like]
        if category_id:
            where.append("category_id = %s")
            params.append(category_id)
        if min_price is not None:
            where.append("asking_price >= %s")
            params.append(min_price)
        if max_price is not None:
            where.append("asking_price <= %s")
            params.append(max_price)

        where_sql = " AND ".join(where)
        order_sql = cls.SORTS.get(sort, cls.SORTS["newest"])  # whitelist, never user text
        total = cls._db().fetch_value(f"SELECT COUNT(*) FROM {cls.VIEW} WHERE {where_sql}", params, 0)
        rows = cls._db().fetch_all(
            f"SELECT * FROM {cls.VIEW} WHERE {where_sql} ORDER BY {order_sql} LIMIT %s OFFSET %s",
            (*params, per_page, max(page - 1, 0) * per_page),
        )
        return [cls.from_row(r) for r in rows], total

    @classmethod
    def by_seller(cls, seller_id):
        rows = cls._db().fetch_all(
            f"SELECT * FROM {cls.VIEW} WHERE seller_id = %s ORDER BY updated_at DESC", (seller_id,))
        return [cls.from_row(r) for r in rows]

    @classmethod
    def open_to(cls, buyer_id):
        """Every listing this person could buy."""
        rows = cls._db().fetch_all(
            f"SELECT * FROM {cls.VIEW} WHERE status = 'active' AND {cls.PUBLIC} AND seller_id <> %s", (buyer_id,))
        return [cls.from_row(r) for r in rows]

    @classmethod
    def similar(cls, listing, limit=3):
        rows = cls._db().fetch_all(
            f"SELECT * FROM {cls.VIEW} WHERE category_id = %s AND id <> %s AND status = 'active' "
            f"AND {cls.PUBLIC} "
            "ORDER BY ABS(asking_price - %s) LIMIT %s",
            (listing.category_id, listing.id, listing.asking_price, limit),
        )
        return [cls.from_row(r) for r in rows]

    @classmethod
    def marketplace_stats(cls):
        return cls._db().fetch_one(
            "SELECT COUNT(*) AS active_listings, COALESCE(SUM(asking_price), 0) AS total_value, "
            "COUNT(DISTINCT category_id) AS industries "
            f"FROM {cls.VIEW} WHERE status = 'active' AND {cls.PUBLIC}"
        )

    # ---------- checking by an administrator ----------
    @classmethod
    def for_checking(cls, verification="pending"):
        """Drafts are not finished, so nobody has to look at them."""
        rows = cls._db().fetch_all(
            f"SELECT * FROM {cls.VIEW} WHERE verification = %s AND status <> 'draft' ORDER BY updated_at",
            (verification,))
        return [cls.from_row(r) for r in rows]

    @classmethod
    def check_counts(cls):
        rows = cls._db().fetch_all(
            "SELECT verification, COUNT(*) AS total FROM listings WHERE status <> 'draft' GROUP BY verification")
        return {**dict.fromkeys(cls.CHECKS, 0), **{row["verification"]: row["total"] for row in rows}}
