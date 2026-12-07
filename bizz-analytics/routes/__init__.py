from . import auth, pages, profile, settings, watchlist


def register_blueprints(app):
    for module in (auth, profile, settings, pages, watchlist):
        app.register_blueprint(module.bp)