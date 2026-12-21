
"""Settings controller: notification preference business logic."""

from app.models.user import User


class SettingsController:
    """Validates and processes notification preference updates."""

    PREF_COLUMNS = {
        "offers": "notify_offers",
        "deals": "notify_deals",
        "marketing": "notify_marketing",
    }

    @staticmethod
    def update_preference(user_id, key, value):
        if (
            not isinstance(key, str)
            or key not in SettingsController.PREF_COLUMNS
            or not isinstance(value, bool)
        ):
            return {
                "success": False,
                "error": "Invalid setting.",
            }

        column = SettingsController.PREF_COLUMNS[key]

        User.update_preference(user_id, column, value)

        return {
            "success": True,
            "message": "Preference saved.",
            "key": key,
            "value": value,
        }
