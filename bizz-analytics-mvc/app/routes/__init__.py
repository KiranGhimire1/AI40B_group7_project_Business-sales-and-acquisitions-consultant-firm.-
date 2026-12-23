from . import auth, pages, profile, settings, support, valuation, watchlist, consultants, review, review_reports, deals


def register_blueprints(app):
    for module in (
        auth, profile, settings, pages, watchlist, valuation,
        support, consultants, review, review_reports, deals
    ):
        app.register_blueprint(module.bp)
