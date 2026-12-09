
from flask import Flask
import config
from app.models.database import Database

def create_app():
    app = Flask(__name__)


    app.secret_key = config.SECRET_KEY
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    with app.app_context():
        Database.create_tables()

    # Every template can use current_user and form_token (see BaseController.template_context)
    from app.controllers.base_controller import BaseController
    app.context_processor(BaseController().template_context)

    @app.after_request
    def do_not_cache_pages(response):
        # After logout the Back button must not show a private page from the browser cache.
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-store, max-age=0"
        return response

    from app.routes.userroutes import UserRoutes
    user_routes =UserRoutes()
    app.register_blueprint(user_routes.registerBlueprint())

    from app.routes.authroutes import AuthRoutes
    auth_routes = AuthRoutes()
    app.register_blueprint(auth_routes.registerBlueprint())

    from app.routes.accountroutes import AccountRoutes
    account_routes = AccountRoutes()
    app.register_blueprint(account_routes.registerBlueprint())

    from app.routes.browseroutes import BrowseRoutes
    browse_routes = BrowseRoutes()
    app.register_blueprint(browse_routes.registerBlueprint())

    return app
