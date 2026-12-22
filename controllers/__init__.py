from controllers.auth_controller import AuthController
from controllers.dashboard_controller import DashboardController
from controllers.deal_controller import DealController
from controllers.listing_controller import ListingController
from controllers.message_controller import MessageController
from controllers.profile_controller import ProfileController


def all_controllers():
    """Every controller the app should mount."""
    return [AuthController(), DashboardController(), ProfileController(),
            ListingController(), DealController(), MessageController()]
