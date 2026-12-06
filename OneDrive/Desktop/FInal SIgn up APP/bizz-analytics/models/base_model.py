from abc import ABC, abstractmethod

from database import Database


class BaseModel(ABC):
    """Parent of every model. Holds the id and the shared lookup logic."""

    TABLE = ""  # set by each subclass

    def __init__(self, record_id=None):
        self._id = record_id

    @property
    def id(self):
        return self._id

    @staticmethod
    def _db():
        return Database.instance()

    @classmethod
    @abstractmethod
    def from_row(cls, row):
        """Build an object from a database row (dict)."""

    @abstractmethod
    def to_dict(self):
        """Safe, JSON-ready view of the object."""

    @classmethod
    def find_by_id(cls, record_id):
        row = cls._db().fetch_one(f"SELECT * FROM {cls.TABLE} WHERE id = %s", (record_id,))
        return cls.from_row(row) if row else None
