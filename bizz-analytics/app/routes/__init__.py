
from . import auth, pages, profile, settings, support, valuation, watchlist


def register_blueprints(app):
    for module in (
        auth,
        profile,
        settings,
        pages,
        watchlist,
        valuation,
        support,
    ):
        app.register_blueprint(module.bp)
