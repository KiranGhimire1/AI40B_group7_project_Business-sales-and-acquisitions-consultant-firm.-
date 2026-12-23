from controllers.auth_controller import AuthController
from controllers.business_controller import BusinessController
from controllers.dashboard_controller import DashboardController
from controllers.home_controller import HomeController
from controllers.listing_controller import ListingController
from controllers.overview_controller import OverviewController
from controllers.profile_controller import ProfileController
from controllers.records_controller import RecordsController
from controllers.voice_controller import VoiceController


def all_controllers():
    """Every controller the app mounts (each one is a Blueprint)."""
    return [HomeController(), AuthController(), OverviewController(), VoiceController(), DashboardController(),
            ListingController(), BusinessController(), RecordsController(), ProfileController()]
