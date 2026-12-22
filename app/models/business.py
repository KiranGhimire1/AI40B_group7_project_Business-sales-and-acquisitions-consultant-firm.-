"""
============================================================
  OOP Concept: INHERITANCE & ENCAPSULATION (Business Model)
============================================================
  - Business INHERITS from BaseModel and gives its own table.
  - The SQL building blocks (__FROM, __where ...) are PRIVATE.
  - Only SELECT queries with %s parameters are used, so user
    input can never change the SQL (no SQL injection).
============================================================
"""

from app.models.base_model import BaseModel


class Business(BaseModel):
    """A business for sale (Browse Business). Helpers on business_listing + valuation."""

    # One shared list: used by the profile, the browse filter and the buyer preferences
    INDUSTRIES = (
        "Agriculture", "Construction", "Education", "Healthcare", "Hospitality", "Manufacturing",
        "Professional Services", "Real Estate", "Restaurant", "Retail", "SaaS", "Technology", "Other",
    )

    # Only listings with one of these statuses are shown to buyers
    BROWSABLE = ("Verified", "Approved", "Published")

    # The sort name from the URL only PICKS one of these fixed strings; it is never put into SQL.
    SORTS = {
        "newest": "b.id DESC",
        "price_asc": "b.asking_price ASC",
        "price_desc": "b.asking_price DESC",
        "profit_desc": "v.profit DESC, b.id DESC",
    }

    # A listing together with its most recent valuation
    __FROM = """
        FROM business_listing b
        LEFT JOIN valuation v
               ON v.listing_id = b.id
              AND v.id = (SELECT MAX(v2.id) FROM valuation v2 WHERE v2.listing_id = b.id)
    """
    __COLUMNS = """
        b.id, b.business_name AS name, b.industry, b.location, b.asking_price, b.description,
        v.revenue, v.profit, v.estimated_value
    """

    @property
    def table(self):
        return "business_listing"

    @staticmethod
    def __escape_like(text):
        """Make % and _ typed by the user match literally inside LIKE."""
        return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    def __status_condition(self):
        marks = ", ".join(["%s"] * len(self.BROWSABLE))
        return f"b.status IN ({marks})", list(self.BROWSABLE)

    def __where(self, filters):
        condition, params = self.__status_condition()
        conditions = [condition]

        if filters.get("q"):
            like = f"%{self.__escape_like(filters['q'])}%"
            conditions.append("(b.business_name LIKE %s OR b.location LIKE %s OR b.industry LIKE %s)")
            params += [like, like, like]
        if filters.get("industry"):
            conditions.append("b.industry = %s")
            params.append(filters["industry"])
        if filters.get("location"):
            conditions.append("b.location LIKE %s")
            params.append(f"%{self.__escape_like(filters['location'])}%")

        ranges = (
            ("price_min", "b.asking_price >="), ("price_max", "b.asking_price <="),
            ("revenue_min", "v.revenue >="), ("revenue_max", "v.revenue <="),
        )
        for key, sql in ranges:
            if filters.get(key) is not None:
                conditions.append(f"{sql} %s")
                params.append(filters[key])
        return " AND ".join(conditions), params

    def search(self, filters, sort="newest", page=1, per_page=12):
        """Return (rows, total_matching) for the browse page."""
        where, params = self.__where(filters)
        order = self.SORTS.get(sort, self.SORTS["newest"])

        total = self._fetch_one(f"SELECT COUNT(*) AS total {self.__FROM} WHERE {where}", params)["total"]
        rows = self._fetch_all(
            f"SELECT {self.__COLUMNS} {self.__FROM} WHERE {where} ORDER BY {order} LIMIT %s OFFSET %s",
            params + [per_page, (page - 1) * per_page],
        )
        return rows, total

    def industries(self):
        """Industries that have at least one browsable listing (fills the dropdown)."""
        condition, params = self.__status_condition()
        rows = self._fetch_all(
            f"SELECT DISTINCT b.industry FROM business_listing b WHERE {condition} ORDER BY b.industry", params
        )
        return [row["industry"] for row in rows]

    def find_visible(self, listing_id):
        """One browsable listing for the profile page, or None."""
        condition, params = self.__status_condition()
        return self._fetch_one(
            f"SELECT {self.__COLUMNS} {self.__FROM} WHERE b.id = %s AND {condition}", [listing_id] + params
        )

    def all_browsable(self, limit=500):
        """Every browsable listing (used by Buyer Matching to score them)."""
        condition, params = self.__status_condition()
        return self._fetch_all(
            f"SELECT {self.__COLUMNS} {self.__FROM} WHERE {condition} ORDER BY b.id DESC LIMIT %s", params + [limit]
        )

    def owned_by(self, user_id):
        """The listings of one seller, whatever their status."""
        return self._fetch_all(
            f"SELECT {self.__COLUMNS} {self.__FROM} WHERE b.seller_id = %s ORDER BY b.id DESC", (user_id,)
        )

    def summary(self):
        """Totals for the dashboard: how many listings and what they ask in total / on average."""
        condition, params = self.__status_condition()
        return self._fetch_one(
            "SELECT COUNT(*) AS total, COALESCE(SUM(b.asking_price), 0) AS total_ask, "
            f"COALESCE(AVG(b.asking_price), 0) AS average_ask FROM business_listing b WHERE {condition}", params
        )

    def latest(self, limit=5):
        """The newest browsable listings (dashboard)."""
        condition, params = self.__status_condition()
        return self._fetch_all(
            f"SELECT {self.__COLUMNS} {self.__FROM} WHERE {condition} ORDER BY b.id DESC LIMIT %s", params + [limit]
        )
