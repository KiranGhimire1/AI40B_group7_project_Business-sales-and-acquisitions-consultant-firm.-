from app.models.analytics import Analytics


class AnalyticsController:
    """Coordinates analytics dashboard requests for US-19."""

    ALLOWED_ROLES = ("seller", "consultant", "admin")

    @staticmethod
    def get_dashboard(user, filters=None):
        if user["role"] not in AnalyticsController.ALLOWED_ROLES:
            return None, "Only sellers, consultants and administrators can access analytics."

        try:
            result = Analytics.get_dashboard(user, filters)
        except ValueError as exc:
            return None, str(exc)

        return result, None
