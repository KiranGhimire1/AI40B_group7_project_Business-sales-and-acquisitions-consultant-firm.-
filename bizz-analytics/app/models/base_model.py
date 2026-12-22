"""Base model providing shared database operations."""

from app.database.db import execute, query_one, query_all


class BaseModel:
    """Parent class for application database models."""

    @staticmethod
    def execute_query(sql, params=()):
        return execute(sql, params)

    @staticmethod
    def fetch_one(sql, params=()):
        return query_one(sql, params)

    @staticmethod
    def fetch_all(sql, params=()):
        return query_all(sql, params)
