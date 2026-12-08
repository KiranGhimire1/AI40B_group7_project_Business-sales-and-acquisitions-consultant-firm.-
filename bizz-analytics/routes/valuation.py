"""Sprint 2: Business Valuation."""

import math

from flask import Blueprint, Response, g, jsonify, request, render_template

from database.db import execute, query_one, get_db, now_iso
from utils.decorators import login_required

bp = Blueprint("valuation", __name__)

CURRENCY = "NPR"
MAX_NAME_LENGTH = 120
MAX_AMOUNT = 1e15  # sanity limit on any financial input

# Industry multiples are illustrative until approved by the team.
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

# Columns saved to business_valuations (besides user_id and timestamps).
SAVE_COLUMNS = [
    "business_name", "industry", "currency",
    "annual_revenue", "annual_profit", "total_assets", "total_liabilities",
    "revenue_multiple", "revenue_value",
    "profit_multiple", "profit_value",
    "asset_value", "estimated_value", "valuation_method", "assumptions",
]


def _to_number(value, label):
    """Convert one input to a finite float. Booleans are rejected."""
    if isinstance(value, bool):
        raise ValueError(label)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(label)
    if not math.isfinite(number) or abs(number) > MAX_AMOUNT:
        raise ValueError(label)
    return number


def calculate_valuation(data):
    """Calculate revenue, profit and asset-based estimates.

    Returns (result_dict, None) on success or (None, error_message).
    """
    if not isinstance(data, dict):
        return None, "Invalid request."

    business_name = str(data.get("business_name", "")).strip()
    industry = str(data.get("industry", "")).strip()

    if not business_name:
        return None, "Business name is required."
    if len(business_name) > MAX_NAME_LENGTH:
        return None, f"Business name must be {MAX_NAME_LENGTH} characters or fewer."
    if industry not in INDUSTRY_MULTIPLES:
        return None, "Please select a valid industry."

    try:
        revenue = _to_number(data.get("annual_revenue", 0), "annual revenue")
        profit = _to_number(data.get("annual_profit", 0), "annual profit")
        assets = _to_number(data.get("total_assets", 0), "total assets")
        liabilities = _to_number(data.get("total_liabilities", 0), "total liabilities")
    except ValueError as exc:
        return None, f"Invalid or out-of-range value for {exc}. Enter valid numbers."

    if revenue < 0 or assets < 0 or liabilities < 0:
        return None, "Revenue, assets and liabilities cannot be negative."

    multiples = INDUSTRY_MULTIPLES[industry]

    revenue_value = revenue * multiples["revenue"]
    profit_value = max(profit, 0) * multiples["profit"]  # losses give no profit value
    asset_value = assets - liabilities  # net assets; may be negative (shown as-is)

    # Show the three methods separately.
    # Headline: profit method if profitable, else revenue, else net assets.
    # Never below zero.
    if profit > 0:
        estimated_value, method = profit_value, "profit_based"
    elif revenue > 0:
        estimated_value, method = revenue_value, "revenue_based"
    else:
        estimated_value, method = max(asset_value, 0), "asset_based"

    return {
        "business_name": business_name,
        "industry": industry,
        "currency": CURRENCY,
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
        "assumptions": ASSUMPTIONS,
    }, None


def _own_valuation(valuation_id):
    """Fetch a valuation only if it belongs to the logged-in user."""
    return query_one(
        "SELECT * FROM business_valuations WHERE id = ? AND user_id = ?",
        (valuation_id, g.user["id"]),
    )


@bp.get("/valuation")
@login_required
def valuation_page():
    from routes.profile import fresh_user

    return render_template(
        "valuation.html",
        user=fresh_user(),
        active="valuation"
    )


@bp.post("/api/valuation/calculate")
@login_required
def calculate():
    result, error = calculate_valuation(request.get_json(silent=True) or {})
    if error:
        return jsonify(error=error), 400
    return jsonify(result)


@bp.post("/api/valuations")
@login_required
def save_valuation():
    result, error = calculate_valuation(request.get_json(silent=True) or {})
    if error:
        return jsonify(error=error), 400

    timestamp = now_iso()
    placeholders = ", ".join("?" * len(SAVE_COLUMNS))
    valuation_id = execute(
        f"INSERT INTO business_valuations "
        f"(user_id, {', '.join(SAVE_COLUMNS)}, created_at, updated_at) "
        f"VALUES (?, {placeholders}, ?, ?)",
        (g.user["id"], *[result[c] for c in SAVE_COLUMNS], timestamp, timestamp),
    )
    return jsonify(id=valuation_id, **result), 201


@bp.get("/api/valuations")
@login_required
def list_valuations():
    rows = get_db().execute(
        "SELECT id, business_name, industry, estimated_value, currency, created_at "
        "FROM business_valuations WHERE user_id = ? "
        "ORDER BY created_at DESC LIMIT 50",
        (g.user["id"],),
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@bp.get("/api/valuations/<int:valuation_id>")
@login_required
def get_valuation(valuation_id):
    row = _own_valuation(valuation_id)
    if not row:
        return jsonify(error="Valuation not found."), 404
    return jsonify(dict(row))


@bp.delete("/api/valuations/<int:valuation_id>")
@login_required
def delete_valuation(valuation_id):
    if not _own_valuation(valuation_id):
        return jsonify(error="Valuation not found."), 404
    execute(
        "DELETE FROM business_valuations WHERE id = ? AND user_id = ?",
        (valuation_id, g.user["id"]),
    )
    return jsonify(ok=True)


@bp.get("/api/valuations/<int:valuation_id>/download")
@login_required
def download_valuation(valuation_id):
    v = _own_valuation(valuation_id)
    if not v:
        return jsonify(error="Valuation not found."), 404

    cur = v["currency"]
    lines = [
        "BUSINESS VALUATION SUMMARY",
        f"Business: {v['business_name']}",
        f"Industry: {v['industry']}",
        f"Date: {str(v['created_at'])[:10]}",
        "",
        f"Annual revenue: {cur} {v['annual_revenue']:,.0f}",
        f"Annual profit: {cur} {v['annual_profit']:,.0f}",
        f"Total assets: {cur} {v['total_assets']:,.0f}",
        f"Total liabilities: {cur} {v['total_liabilities']:,.0f}",
        "",
        "Breakdown:",
        f"  Revenue method ({v['revenue_multiple']}x): {cur} {v['revenue_value']:,.0f}",
        f"  Profit method ({v['profit_multiple']}x): {cur} {v['profit_value']:,.0f}",
        f"  Net asset value: {cur} {v['asset_value']:,.0f}",
        "",
        f"Estimated value ({v['valuation_method']}): {cur} {v['estimated_value']:,.0f}",
        "",
        v["assumptions"] or "",
    ]
    filename = f"valuation_{valuation_id}.txt"
    return Response(
        "\n".join(lines),
        mimetype="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )