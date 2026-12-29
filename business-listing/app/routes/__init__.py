from app.routes.admin_routes import AdminRoutes
from app.routes.auth_routes import AuthRoutes
from app.routes.business_routes import BusinessRoutes
from app.routes.calendar_routes import CalendarRoutes
from app.routes.checklist_routes import ChecklistRoutes
from app.routes.consultant_routes import ConsultantRoutes
from app.routes.dashboard_routes import DashboardRoutes
from app.routes.deal_routes import DealRoutes
from app.routes.document_routes import DocumentRoutes
from app.routes.home_routes import HomeRoutes
from app.routes.listing_routes import ListingRoutes
from app.routes.match_routes import MatchRoutes
from app.routes.message_routes import MessageRoutes
from app.routes.nda_routes import NdaRoutes
from app.routes.notification_routes import NotificationRoutes
from app.routes.overview_routes import OverviewRoutes
from app.routes.payment_routes import PaymentRoutes
from app.routes.preference_routes import PreferenceRoutes
from app.routes.profile_routes import ProfileRoutes
from app.routes.records_routes import RecordsRoutes
from app.routes.report_routes import ReportRoutes
from app.routes.share_routes import ShareRoutes
from app.routes.support_routes import SupportRoutes
from app.routes.voice_routes import VoiceRoutes

ALL_ROUTES = (HomeRoutes, AuthRoutes, OverviewRoutes, VoiceRoutes, DashboardRoutes, ListingRoutes, BusinessRoutes,
              RecordsRoutes, ProfileRoutes, AdminRoutes, NotificationRoutes, MessageRoutes, MatchRoutes, DealRoutes,
              NdaRoutes, DocumentRoutes, ChecklistRoutes, CalendarRoutes, SupportRoutes, ConsultantRoutes,
              PaymentRoutes, ReportRoutes, ShareRoutes, PreferenceRoutes)


def register_routes(app):
    """Adds the blueprint of every part of the site to the app."""
    for routes in ALL_ROUTES:
        app.register_blueprint(routes().blueprint)
