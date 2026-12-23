
from flask import Flask
import config
from app.models.database import Database

def create_app():
    app = Flask(__name__)


    app.secret_key = config.SECRET_KEY
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

    with app.app_context():
        Database.create_tables()
        # Additive MySQL 8.0 tables for the new payments and due-diligence workflows.
        from app.models.deal_services import DealServices
        DealServices.ensure_schema()

    # Every template can use current_user and form_token (see BaseController.template_context)
    from app.controllers.base_controller import BaseController
    app.context_processor(BaseController().template_context)

    @app.after_request
    def do_not_cache_pages(response):
        # After logout the Back button must not show a private page from the browser cache.
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-store, max-age=0"
        return response

    from app.routes.user_routes import UserRoutes
    user_routes = UserRoutes()
    app.register_blueprint(user_routes.register())

    from app.routes.auth_routes import AuthRoutes
    auth_routes = AuthRoutes()
    app.register_blueprint(auth_routes.register())

    from app.routes.profile_routes import ProfileRoutes
    profile_routes = ProfileRoutes()
    app.register_blueprint(profile_routes.register())

    from app.routes.browse_routes import BrowseRoutes
    browse_routes = BrowseRoutes()
    app.register_blueprint(browse_routes.register())

    from app.routes.buyer_matching_routes import BuyerMatchingRoutes
    matching_routes = BuyerMatchingRoutes()
    app.register_blueprint(matching_routes.register())

    from app.routes.due_diligence_routes import DueDiligenceRoutes
    app.register_blueprint(DueDiligenceRoutes().register())

    from app.controllers.deal_services_controller import register_deal_routes
    register_deal_routes(app)

    return app
