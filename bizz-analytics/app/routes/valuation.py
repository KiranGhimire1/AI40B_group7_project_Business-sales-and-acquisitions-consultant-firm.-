
"""Sprint 2: Business Valuation Routes."""

from flask import Blueprint, Response, g, jsonify, request, render_template

from app.utils.decorators import login_required
from app.controllers.valuation_controller import ValuationController

bp = Blueprint("valuation", __name__)


@bp.get("/valuation")
@login_required
def valuation_page():
    from app.routes.profile import fresh_user

    return render_template(
        "valuation.html",
        user=fresh_user(),
        active="valuation"
    )


@bp.post("/api/valuation/calculate")
@login_required
def calculate():
    result, error = ValuationController.calculate(
        request.get_json(silent=True) or {}
    )

    if error:
        return jsonify(error=error), 400

    return jsonify(result)


@bp.post("/api/valuations")
@login_required
def save_valuation():
    result, error = ValuationController.save(
        g.user["id"],
        request.get_json(silent=True) or {}
    )

    if error:
        return jsonify(error=error), 400

    return jsonify(result), 201


@bp.get("/api/valuations")
@login_required
def list_valuations():
    rows = ValuationController.get_all(g.user["id"])
    return jsonify([dict(row) for row in rows])


@bp.get("/api/valuations/<int:valuation_id>")
@login_required
def get_valuation(valuation_id):
    row = ValuationController.get_by_id(
        valuation_id, g.user["id"]
    )

    if not row:
        return jsonify(error="Valuation not found."), 404

    return jsonify(dict(row))


@bp.delete("/api/valuations/<int:valuation_id>")
@login_required
def delete_valuation(valuation_id):
    deleted = ValuationController.delete(
        valuation_id, g.user["id"]
    )

    if not deleted:
        return jsonify(error="Valuation not found."), 404

    return jsonify(ok=True)


@bp.get("/api/valuations/<int:valuation_id>/download")
@login_required
def download_valuation(valuation_id):
    v = ValuationController.get_by_id(
        valuation_id, g.user["id"]
    )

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
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
