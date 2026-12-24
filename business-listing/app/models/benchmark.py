from app.models.base_model import BaseModel


class Benchmark(BaseModel):
    """Industry median for one metric (for example: SaaS recurring revenue = 75%)."""

    TABLE = "industry_benchmarks"

    def __init__(self, record_id=None, category_id=None, metric_code="", label="", value=0.0,
                 unit="pct", higher_is_better=True):
        super().__init__(record_id)
        self._category_id = category_id
        self._metric_code = metric_code
        self._label = label
        self._value = value
        self._unit = unit
        self._higher_is_better = higher_is_better

    metric_code = property(lambda self: self._metric_code)
    label = property(lambda self: self._label)
    value = property(lambda self: self._value)
    unit = property(lambda self: self._unit)
    higher_is_better = property(lambda self: self._higher_is_better)

    def compare(self, actual):
        """Score 0..1 for how the actual value stacks up against this benchmark."""
        if actual is None:
            return 0.5
        if self._higher_is_better:
            ratio = actual / self._value if self._value else 1
        else:
            ratio = self._value / actual if actual else 1.25
        return max(0.0, min(ratio, 1.25)) / 1.25

    def is_beaten_by(self, actual):
        if actual is None:
            return False
        return actual >= self._value if self._higher_is_better else actual <= self._value

    def to_dict(self):
        return {"code": self._metric_code, "label": self._label, "value": self._value,
                "unit": self._unit, "higher_is_better": self._higher_is_better}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["category_id"], row["metric_code"], row["label"],
                   cls._num(row["value"]), row["unit"], bool(row["higher_is_better"]))

    @classmethod
    def for_category(cls, category_id):
        rows = cls._db().fetch_all(
            "SELECT * FROM industry_benchmarks WHERE category_id = %s ORDER BY sort_order", (category_id,))
        return {r["metric_code"]: cls.from_row(r) for r in rows}
