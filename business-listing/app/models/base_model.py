from abc import ABC, abstractmethod
from decimal import Decimal

from app.models.database import Database


class BaseModel(ABC):
    """Parent of every model (inheritance + abstraction).

    Holds the primary key and the lookups every table shares. Each child class
    sets TABLE and implements from_row() and to_dict().
    """

    TABLE = ""  # set by each subclass

    def __init__(self, record_id=None):
        self._id = record_id

    @property
    def id(self):
        return self._id

    # ---------- shared helpers ----------
    @staticmethod
    def _db():
        return Database.instance()

    @staticmethod
    def _num(value, default=0.0):
        """MySQL DECIMAL comes back as Decimal; turn it into float for maths and JSON."""
        if value is None:
            return default
        return float(value) if isinstance(value, (Decimal, int, float)) else float(value)

    # ---------- contract for subclasses ----------
    @classmethod
    @abstractmethod
    def from_row(cls, row):
        """Build an object from a database row (dict)."""

    @abstractmethod
    def to_dict(self):
        """Safe, JSON-ready view of the object."""

    # ---------- shared queries ----------
    @classmethod
    def find_by_id(cls, record_id):
        row = cls._db().fetch_one(f"SELECT * FROM {cls.TABLE} WHERE id = %s", (record_id,))
        return cls.from_row(row) if row else None

    @classmethod
    def count(cls):
        return cls._db().fetch_value(f"SELECT COUNT(*) FROM {cls.TABLE}", default=0)

    def delete(self):
        self._db().execute(f"DELETE FROM {self.TABLE} WHERE id = %s", (self._id,))

    def __repr__(self):
        return f"<{type(self).__name__} id={self._id}>"
