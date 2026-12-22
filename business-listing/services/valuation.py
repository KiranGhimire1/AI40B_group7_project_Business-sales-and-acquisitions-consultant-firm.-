"""Valuation engine: turns a business's yearly figures + industry benchmarks into the dashboard numbers."""


class ValuationEngine:
    """Values a business as EBITDA x multiple, where the multiple starts at the industry
    default and moves up or down with how the business compares to its benchmarks."""

    MIN_MULTIPLE = 1.0
    TOP_QUARTILE_FACTOR = 1.35

    def __init__(self, business, history, benchmarks):
        self.__business = business
        self.__history = history            # list[FinancialRecord], oldest first
        self.__benchmarks = benchmarks      # {metric_code: Benchmark}

    # ---------- basic access ----------
    @property
    def business(self):
        return self.__business

    @property
    def history(self):
        return list(self.__history)

    @property
    def has_data(self):
        return bool(self.__history)

    @property
    def latest(self):
        return self.__history[-1] if self.__history else None

    @property
    def previous(self):
        return self.__history[-2] if len(self.__history) >= 2 else None

    def benchmark(self, code):
        return self.__benchmarks.get(code)

    # ---------- metrics ----------
    @staticmethod
    def metrics_of(record):
        """The values we compare against benchmarks, keyed by metric code."""
        if record is None:
            return {}
        return {
            "gross_margin": record.gross_margin,
            "ebitda_margin": record.ebitda_margin,
            "recurring_revenue": record.recurring_revenue_pct,
            "revenue_growth": record.growth_pct,
            "customer_concentration": record.top_customer_pct,
            "owner_hours": record.owner_hours_per_week,
            "cac": record.cac,
        }

    def metric(self, code, record=None):
        return self.metrics_of(record or self.latest).get(code)

    # ---------- multiple + valuation ----------
    def multiple_adjustments(self, record=None):
        """List of (reason, change) applied to the industry multiple."""
        record = record or self.latest
        m = self.metrics_of(record)
        rules = []

        def check(code, beats_delta, misses_delta, beats_text, misses_text):
            bench = self.benchmark(code)
            if bench is None or m.get(code) is None:
                return
            if bench.is_beaten_by(m[code]):
                if beats_delta:
                    rules.append((beats_text, beats_delta))
            elif misses_delta:
                rules.append((misses_text, misses_delta))

        check("recurring_revenue", 0.5, -0.2, "Strong recurring revenue", "Low recurring revenue")
        check("revenue_growth", 0.4, -0.2, "Above-industry growth", "Below-industry growth")
        check("ebitda_margin", 0.3, 0.0, "Healthy EBITDA margin", "")
        check("customer_concentration", 0.0, -0.5, "", "Customer concentration risk")
        check("owner_hours", 0.0, -0.4, "", "Owner dependency")
        return rules

    def multiple(self, record=None):
        record = record or self.latest
        if record is None:
            return self.__business.default_multiple
        value = self.__business.default_multiple + sum(d for _, d in self.multiple_adjustments(record))
        return round(max(value, self.MIN_MULTIPLE), 2)

    def valuation(self, record=None):
        record = record or self.latest
        if record is None:
            return 0.0
        return round(max(record.ebitda, 0) * self.multiple(record), -3)

    def valuation_change_pct(self):
        if self.previous is None:
            return None
        before = self.valuation(self.previous)
        if not before:
            return None
        return round((self.valuation() - before) / before * 100, 1)

    def health_score(self):
        """0-100: the average of how every metric compares with its benchmark."""
        if not self.has_data or not self.__benchmarks:
            return 0
        scores = [b.compare(self.metric(code)) for code, b in self.__benchmarks.items()]
        return round(sum(scores) / len(scores) * 100)

    @staticmethod
    def health_label(score):
        if score >= 80:
            return "Excellent"
        if score >= 65:
            return "Good"
        if score >= 50:
            return "Fair"
        return "Needs work"

    # ---------- chart / table payloads ----------
    def benchmark_rows(self):
        rows = []
        for code, bench in self.__benchmarks.items():
            yours = self.metric(code)
            rows.append({
                "code": code, "label": bench.label, "unit": bench.unit,
                "yours": yours, "industry": bench.value,
                "better": bench.is_beaten_by(yours),
                "higher_is_better": bench.higher_is_better,
            })
        return rows

    def multiple_bars(self):
        base = self.__business.default_multiple
        return [
            {"label": "Your business", "value": self.multiple()},
            {"label": "Industry median", "value": round(base, 2)},
            {"label": "Top quartile", "value": round(base * self.TOP_QUARTILE_FACTOR, 2)},
        ]

    def trend(self):
        return [{"year": r.fiscal_year, "revenue": r.revenue, "ebitda": r.ebitda,
                 "growth": r.growth_pct, "valuation": self.valuation(r)} for r in self.__history]

    def summary(self):
        latest = self.latest
        score = self.health_score()
        return {
            "has_data": self.has_data,
            "business": self.__business.to_dict(),
            "year": latest.fiscal_year if latest else None,
            "valuation": self.valuation(),
            "valuation_change_pct": self.valuation_change_pct(),
            "multiple": self.multiple(),
            "adjustments": [{"reason": r, "change": d} for r, d in self.multiple_adjustments()],
            "health_score": score,
            "health_label": self.health_label(score),
            "revenue": latest.revenue if latest else 0,
            "ebitda": latest.ebitda if latest else 0,
            "ebitda_margin": latest.ebitda_margin if latest else 0,
            "benchmark_margin": self.benchmark("ebitda_margin").value if self.benchmark("ebitda_margin") else None,
            "benchmarks": self.benchmark_rows(),
            "multiples": self.multiple_bars(),
            "trend": self.trend(),
        }
