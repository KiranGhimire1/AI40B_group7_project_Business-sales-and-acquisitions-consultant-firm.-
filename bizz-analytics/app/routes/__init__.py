from . import analytics, auth, pages, profile, settings, support, valuation, watchlist, consultants, review, review_reports, deals, listings


def register_blueprints(app):
    for module in (
        analytics, auth, profile, settings, pages, watchlist, valuation,
        support, consultants, review, review_reports, deals, listings
    ):
        app.register_blueprint(module.bp)
