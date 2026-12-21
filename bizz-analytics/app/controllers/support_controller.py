
"""Controller for customer support tickets."""

from app.models.support_ticket import SupportTicket


class SupportController:
    """Validates and coordinates support ticket operations."""

    @staticmethod
    def create_ticket(user_id, data):
        if not isinstance(data, dict):
            return False, {"form": "Invalid support request."}

        subject = str(data.get("subject", "")).strip()
        category = str(data.get("category", "General")).strip()
        message = str(data.get("message", "")).strip()

        errors = {}

        if not 5 <= len(subject) <= 120:
            errors["subject"] = "Subject must be between 5 and 120 characters."

        if category not in SupportTicket.CATEGORIES:
            errors["category"] = "Select a valid support category."

        if not 20 <= len(message) <= 5000:
            errors["message"] = "Message must be between 20 and 5000 characters."

        if errors:
            return False, errors

        ticket = SupportTicket.create(
            user_id,
            subject,
            category,
            message,
        )

        return True, ticket

    @staticmethod
    def get_tickets(user_id):
        return SupportTicket.get_all(user_id)

    @staticmethod
    def get_ticket(reference, user_id):
        return SupportTicket.get_by_reference(reference, user_id)
