
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator
from app.models.base_model import BaseModel
from app.models.utils.validators import Validator


class FinancialRecord(BaseModel):
    """One fiscal year of figures for a business."""

    TABLE = "financials"
    FIELDS = (
        "revenue",
        "ebitda",
        "gross_profit",
        "recurring_revenue_pct",
        "top_customer_pct",
        "owner_hours_per_week",
        "marketing_spend",
        "new_customers",
    )

    def __init__(
        self,
        record_id=None,
        business_id=None,
        fiscal_year=None,
        revenue=0.0,
        ebitda=0.0,
        gross_profit=0.0,
        recurring_revenue_pct=0.0,
        top_customer_pct=0.0,
        owner_hours_per_week=0,
        marketing_spend=0.0,
        new_customers=0,
        prev_revenue=None,
    ):
        super().__init__(record_id)
        self._business_id = business_id
        self._fiscal_year = fiscal_year
        self._revenue = revenue
        self._ebitda = ebitda
        self._gross_profit = gross_profit
        self._recurring_revenue_pct = recurring_revenue_pct
        self._top_customer_pct = top_customer_pct
        self._owner_hours_per_week = owner_hours_per_week
        self._marketing_spend = marketing_spend
        self._new_customers = new_customers
        self._prev_revenue = prev_revenue

    fiscal_year = property(lambda self: self._fiscal_year)
    revenue = property(lambda self: self._revenue)
    ebitda = property(lambda self: self._ebitda)
    gross_profit = property(lambda self: self._gross_profit)
    recurring_revenue_pct = property(lambda self: self._recurring_revenue_pct)
    top_customer_pct = property(lambda self: self._top_customer_pct)
    owner_hours_per_week = property(lambda self: self._owner_hours_per_week)
    marketing_spend = property(lambda self: self._marketing_spend)
    new_customers = property(lambda self: self._new_customers)

    # ---------- derived metrics ----------
    @property
    def ebitda_margin(self):
        return (
            round(self._ebitda / self._revenue * 100, 1)
            if self._revenue else 0.0
        )

    @property
    def gross_margin(self):
        return (
            round(self._gross_profit / self._revenue * 100, 1)
            if self._revenue else 0.0
        )

    @property
    def growth_pct(self):
        if not self._prev_revenue:
            return None
        return round(
            (self._revenue - self._prev_revenue)
            / self._prev_revenue * 100,
            1,
        )

    @property
    def cac(self):
        """Customer acquisition cost = marketing spend / new customers."""
        return (
            round(self._marketing_spend / self._new_customers, 0)
            if self._new_customers else None
        )

    def to_dict(self):
        return {
            "fiscal_year": self._fiscal_year,
            "revenue": self._revenue,
            "ebitda": self._ebitda,
            "gross_profit": self._gross_profit,
            "recurring_revenue_pct": self._recurring_revenue_pct,
            "top_customer_pct": self._top_customer_pct,
            "owner_hours_per_week": self._owner_hours_per_week,
            "marketing_spend": self._marketing_spend,
            "new_customers": self._new_customers,
            "ebitda_margin": self.ebitda_margin,
            "gross_margin": self.gross_margin,
            "growth_pct": self.growth_pct,
            "cac": self.cac,
        }

    @classmethod
    def from_row(cls, row):
        n = cls._num
        return cls(
            row["id"],
            row["business_id"],
            row["fiscal_year"],
            n(row["revenue"]),
            n(row["ebitda"]),
            n(row["gross_profit"]),
            n(row["recurring_revenue_pct"]),
            n(row["top_customer_pct"]),
            int(row["owner_hours_per_week"] or 0),
            n(row["marketing_spend"]),
            int(row["new_customers"] or 0),
            n(row.get("prev_revenue"), None),
        )

    # ---------- queries ----------
    @classmethod
    def history_for(cls, business_id):
        """Return financial history, oldest first, with previous-year revenue."""
        rows = cls._db().fetch_all(
            "SELECT f.*, LAG(f.revenue) OVER (ORDER BY f.fiscal_year) "
            "AS prev_revenue "
            "FROM financials f WHERE f.business_id = %s "
            "ORDER BY f.fiscal_year",
            (business_id,),
        )
        return [cls.from_row(row) for row in rows]

    @classmethod
    def upsert(cls, business_id, data):
        """Validate and save one fiscal year's financial figures."""
        errors = Validator.financials(data)
        if errors:
            raise ValueError(f"Invalid financial data: {errors}")

        values = [
            Validator.to_number(
                data.get(field),
                whole=field in ("owner_hours_per_week", "new_customers"),
            )
            for field in cls.FIELDS
        ]

        year = Validator.to_number(
            data.get("fiscal_year"),
            whole=True,
        )

        cls._db().execute(
            "INSERT INTO financials (business_id, fiscal_year, revenue, ebitda, gross_profit, "
            "recurring_revenue_pct, top_customer_pct, owner_hours_per_week, marketing_spend, new_customers) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) AS new "
            "ON DUPLICATE KEY UPDATE revenue = new.revenue, ebitda = new.ebitda, "
            "gross_profit = new.gross_profit, recurring_revenue_pct = new.recurring_revenue_pct, "
            "top_customer_pct = new.top_customer_pct, owner_hours_per_week = new.owner_hours_per_week, "
            "marketing_spend = new.marketing_spend, new_customers = new.new_customers",
            (business_id, year, *values),
        )

        return year

    @classmethod
    def delete_year(cls, business_id, fiscal_year):
        _, count = cls._db().execute(
            "DELETE FROM financials WHERE business_id = %s AND fiscal_year = %s",
            (business_id, fiscal_year),
        )
        return count > 0
