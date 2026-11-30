from . import auth, pages, profile, settings


def register_blueprints(app):
    for module in (auth, profile, settings, pages):
        app.register_blueprint(module.bp)
