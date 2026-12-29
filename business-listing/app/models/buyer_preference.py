from app.models.record import Record
from app.models.utils.validators import Validator


class BuyerPreference(Record):
    """What one buyer is looking for. Anything left empty does not count."""

    TABLE = "buyer_preferences"
    NUMBERS = ("min_price", "max_price", "min_revenue", "min_ebitda")

    @property
    def categories(self):
        return {int(number) for number in self.category_ids.split(",") if number}

    @property
    def places(self):
        return [place.strip() for place in self.locations.split(",") if place.strip()]

    @property
    def is_empty(self):
        return not (self.categories or self.places or any(getattr(self, name) is not None for name in self.NUMBERS))

    @classmethod
    def for_user(cls, user_id):
        return cls._one("SELECT * FROM buyer_preferences WHERE user_id = %s", (user_id,))

    @classmethod
    def others(cls, user_id):
        """The wishes of every other buyer, with the name to show."""
        return cls._all("SELECT p.*, u.full_name, u.company FROM buyer_preferences p JOIN users u ON u.id = p.user_id "
                        "WHERE p.user_id <> %s AND u.is_active = 1", (user_id,))

    @classmethod
    def save(cls, user_id, category_ids, data):
        values = (",".join(str(number) for number in sorted(category_ids)), str(data.get("locations", "")).strip(),
                  *(Validator.to_number(data.get(name)) for name in cls.NUMBERS))
        cls._db().execute(
            "INSERT INTO buyer_preferences (user_id, category_ids, locations, min_price, max_price, min_revenue, "
            "min_ebitda) VALUES (%s, %s, %s, %s, %s, %s, %s) AS new ON DUPLICATE KEY UPDATE "
            "category_ids=new.category_ids, locations=new.locations, min_price=new.min_price, "
            "max_price=new.max_price, min_revenue=new.min_revenue, min_ebitda=new.min_ebitda", (user_id, *values))
