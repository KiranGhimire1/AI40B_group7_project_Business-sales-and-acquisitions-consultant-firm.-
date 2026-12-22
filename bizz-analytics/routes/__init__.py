from . import auth, pages, profile, settings, watchlist, valuation, dashboard
from . import listings, admin, meetings 


def register_blueprints(app):
    for module in (
        auth,
        profile,
        settings,
        pages,
        watchlist,
        valuation,
        dashboard,
        listings,   
        admin,
        meetings,      
    ):
        app.register_blueprint(module.bp)