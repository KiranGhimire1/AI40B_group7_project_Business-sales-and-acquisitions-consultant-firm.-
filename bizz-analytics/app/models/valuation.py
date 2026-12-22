
"""Sprint 2: Business Valuation Model."""

import math

from app.database.db import execute, query_one, query_all, now_iso


class Valuation:
    """Handles valuation calculations and database operations."""

    CURRENCY = "NPR"
    MAX_NAME_LENGTH = 120
    MAX_AMOUNT = 1e15

    INDUSTRY_MULTIPLES = {
        "Retail": {"revenue": 0.5, "profit": 3.0},
        "Technology": {"revenue": 2.0, "profit": 6.0},
        "Manufacturing": {"revenue": 0.8, "profit": 4.0},
        "Food & Beverage": {"revenue": 0.6, "profit": 3.5},
        "Healthcare": {"revenue": 1.5, "profit": 5.0},
        "Other": {"revenue": 0.5, "profit": 3.0},
    }

    ASSUMPTIONS = (
        "Illustrative industry multiples. "
        "Not verified market benchmarks or a guaranteed selling price."
    )

    SAVE_COLUMNS = [
        "business_name", "industry", "currency",
        "annual_revenue", "annual_profit", "total_assets",
        "total_liabilities", "revenue_multiple", "revenue_value",
        "profit_multiple", "profit_value", "asset_value",
        "estimated_value", "valuation_method", "assumptions",
    ]

    @staticmethod
    def _to_number(value, label):
        """Convert input to a finite float."""
        if isinstance(value, bool):
            raise ValueError(label)

        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(label)

        if not math.isfinite(number) or abs(number) > Valuation.MAX_AMOUNT:
            raise ValueError(label)

        return number

    @classmethod
    def calculate(cls, data):
        """Calculate business valuation estimates."""

        if not isinstance(data, dict):
            return None, "Invalid request."

        business_name = str(data.get("business_name", "")).strip()
        industry = str(data.get("industry", "")).strip()

        if not business_name:
            return None, "Business name is required."

        if len(business_name) > cls.MAX_NAME_LENGTH:
            return None, (
                f"Business name must be "
                f"{cls.MAX_NAME_LENGTH} characters or fewer."
            )

        if industry not in cls.INDUSTRY_MULTIPLES:
            return None, "Please select a valid industry."

        try:
            revenue = cls._to_number(
                data.get("annual_revenue", 0), "annual revenue"
            )
            profit = cls._to_number(
                data.get("annual_profit", 0), "annual profit"
            )
            assets = cls._to_number(
                data.get("total_assets", 0), "total assets"
            )
            liabilities = cls._to_number(
                data.get("total_liabilities", 0), "total liabilities"
            )
        except ValueError as exc:
            return None, (
                f"Invalid or out-of-range value for {exc}. "
                "Enter valid numbers."
            )

        if revenue < 0 or assets < 0 or liabilities < 0:
            return None, (
                "Revenue, assets and liabilities cannot be negative."
            )

        multiples = cls.INDUSTRY_MULTIPLES[industry]

        revenue_value = revenue * multiples["revenue"]
        profit_value = max(profit, 0) * multiples["profit"]
        asset_value = assets - liabilities

        if profit > 0:
            estimated_value = profit_value
            method = "profit_based"
        elif revenue > 0:
            estimated_value = revenue_value
            method = "revenue_based"
        else:
            estimated_value = max(asset_value, 0)
            method = "asset_based"

        return {
            "business_name": business_name,
            "industry": industry,
            "currency": cls.CURRENCY,
            "annual_revenue": revenue,
            "annual_profit": profit,
            "total_assets": assets,
            "total_liabilities": liabilities,
            "revenue_multiple": multiples["revenue"],
            "revenue_value": round(revenue_value, 2),
            "profit_multiple": multiples["profit"],
            "profit_value": round(profit_value, 2),
            "asset_value": round(asset_value, 2),
            "estimated_value": round(estimated_value, 2),
            "valuation_method": method,
            "assumptions": cls.ASSUMPTIONS,
        }, None

    @classmethod
    def save(cls, user_id, result):
        """Save a valuation belonging to a user."""
        timestamp = now_iso()
        placeholders = ", ".join("?" * len(cls.SAVE_COLUMNS))

        return execute(
            f"INSERT INTO business_valuations "
            f"(user_id, {', '.join(cls.SAVE_COLUMNS)}, created_at, updated_at) "
            f"VALUES (?, {placeholders}, ?, ?)",
            (
                user_id,
                *[result[column] for column in cls.SAVE_COLUMNS],
                timestamp,
                timestamp,
            ),
        ).lastrowid

    @staticmethod
    def get_all(user_id):
        """Return the latest 50 valuations belonging to a user."""
        return query_all(
            "SELECT id, business_name, industry, estimated_value, currency, created_at "
            "FROM business_valuations WHERE user_id = ? "
            "ORDER BY created_at DESC, id DESC LIMIT 50",
            (user_id,),
        )

    @staticmethod
    def get_by_id(valuation_id, user_id):
        """Return a valuation only if it belongs to the user."""
        return query_one(
            "SELECT * FROM business_valuations WHERE id = ? AND user_id = ?",
            (valuation_id, user_id),
        )

    @staticmethod
    def delete(valuation_id, user_id):
        """Delete a valuation belonging to a user."""
        return execute(
            "DELETE FROM business_valuations WHERE id = ? AND user_id = ?",
            (valuation_id, user_id),
        ).rowcount
