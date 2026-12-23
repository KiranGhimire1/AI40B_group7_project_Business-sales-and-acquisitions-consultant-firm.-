from controllers.auth_controller import AuthController
from controllers.dashboard_controller import DashboardController
from controllers.profile_controller import ProfileController


def all_controllers():
    """Every controller the app should mount."""
    return [AuthController(), DashboardController(), ProfileController()]
