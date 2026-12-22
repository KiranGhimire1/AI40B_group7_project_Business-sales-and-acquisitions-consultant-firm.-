
"""
============================================================
  OOP Concept: ABSTRACTION & INHERITANCE (Base Model)
============================================================
  - BaseModel is an ABSTRACT class: it cannot be used directly.
  - Every child model (User, Business, ...) must give its table name.
  - Children INHERIT find_by_id, find_by, find_all, count_all
    and delete_by_id for free.
============================================================
"""

from abc import ABC, abstractmethod
from datetime import datetime
from app.models.database import Database


class BaseModel(ABC):
    """Abstract base class for all models."""

    @property
    @abstractmethod
    def table(self):
        """Every child model must give its database table name."""
        pass

    def find_by_id(self, record_id):
        """Find a single record by its ID."""
        db = Database()
        result = db.fetch_one(
            f"SELECT * FROM {self.table} WHERE id = %s", (record_id,)
        )
        db.close()
        return result

    def find_by(self, column, value):
        """Find a single record by any column."""
        db = Database()
        result = db.fetch_one(
            f"SELECT * FROM {self.table} WHERE {column} = %s", (value,)
        )
        db.close()
        return result

    def find_all(self, order_by="id"):
        """Get all records from the table, ordered by a column."""
        db = Database()
        results = db.fetch_all(
            f"SELECT * FROM {self.table} ORDER BY {order_by}"
        )
        db.close()
        return results

    def count_all(self):
        """Count total records in the table."""
        db = Database()
        result = db.fetch_one(
            f"SELECT COUNT(*) AS total FROM {self.table}"
        )
        db.close()
        return result["total"]

    def delete_by_id(self, record_id):
        """Delete a record by its ID."""
        db = Database()
        db.execute(
            f"DELETE FROM {self.table} WHERE id = %s", (record_id,)
        )
        db.close()

    @staticmethod
    def now():
        """Current local time, matching MySQL NOW() and DATETIME values."""
        return datetime.now()

    # ---- Small helpers for child models ----

    def _fetch_one(self, query, params=None):
        db = Database()
        try:
            return db.fetch_one(query, params)
        finally:
            db.close()

    def _fetch_all(self, query, params=None):
        db = Database()
        try:
            return db.fetch_all(query, params)
        finally:
            db.close()

    def _execute(self, query, params=None):
        db = Database()
        try:
            db.execute(query, params)
        finally:
            db.close()
