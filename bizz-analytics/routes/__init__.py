
from . import auth, pages, profile, settings, watchlist, valuation, dashboard


def register_blueprints(app):
    for module in (
        auth,
        profile,
        settings,
        pages,
        watchlist,
        valuation,
        dashboard,
    ):
        app.register_blueprint(module.bp)
