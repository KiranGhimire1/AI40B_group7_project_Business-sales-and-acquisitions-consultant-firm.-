
"""Controller for business valuation operations."""

from app.models.valuation import Valuation


class ValuationController:
    """Coordinates valuation requests with the valuation model."""

    @staticmethod
    def calculate(data):
        return Valuation.calculate(data)

    @staticmethod
    def save(user_id, data):
        result, error = Valuation.calculate(data)

        if error:
            return None, error

        valuation_id = Valuation.save(user_id, result)

        return {"id": valuation_id, **result}, None

    @staticmethod
    def get_all(user_id):
        return Valuation.get_all(user_id)

    @staticmethod
    def get_by_id(valuation_id, user_id):
        return Valuation.get_by_id(valuation_id, user_id)

    @staticmethod
    def delete(valuation_id, user_id):
        return Valuation.delete(valuation_id, user_id)
