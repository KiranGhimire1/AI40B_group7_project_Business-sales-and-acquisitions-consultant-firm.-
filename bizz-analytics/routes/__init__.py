
from . import auth, pages, profile, settings, watchlist, valuation


def register_blueprints(app):
    for module in (
        auth,
        profile,
        settings,
        pages,
        watchlist,
        valuation,
    ):
        app.register_blueprint(module.bp)
