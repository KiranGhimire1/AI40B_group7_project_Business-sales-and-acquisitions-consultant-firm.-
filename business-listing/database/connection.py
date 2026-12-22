"""Database access layer: one class that owns the MySQL connection pool (plain SQL, no ORM)."""
from contextlib import contextmanager

import mysql.connector
from mysql.connector import pooling


class Database:
    """Singleton wrapper around a MySQL 8.0 connection pool.

    Every query in the project goes through this class, written as plain SQL
    with %s placeholders (parameterised, so user input can never inject SQL).
    """

    _instance = None

    def __init__(self, settings):
        self.__settings = {
            "host": settings["DB_HOST"],
            "port": settings["DB_PORT"],
            "user": settings["DB_USER"],
            "password": settings["DB_PASSWORD"],
            "database": settings["DB_NAME"],
            "charset": "utf8mb4",
            "collation": "utf8mb4_0900_ai_ci",
        }
        self.__pool_size = settings["DB_POOL_SIZE"]
        self.__pool = None  # created on first use so the app can start even if MySQL is down

    # ---------- singleton access ----------
    @classmethod
    def initialize(cls, settings):
        cls._instance = cls(settings)
        return cls._instance

    @classmethod
    def instance(cls):
        if cls._instance is None:
            raise RuntimeError("Database.initialize() has not been called.")
        return cls._instance

    # ---------- internals (private) ----------
    def __get_pool(self):
        if self.__pool is None:
            self.__pool = pooling.MySQLConnectionPool(
                pool_name="listing_pool", pool_size=self.__pool_size, **self.__settings
            )
        return self.__pool

    @contextmanager
    def __cursor(self):
        connection = self.__get_pool().get_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            yield cursor
            connection.commit()
        except mysql.connector.Error:
            connection.rollback()
            raise
        finally:
            cursor.close()
            connection.close()  # returns the connection to the pool

    # ---------- public API ----------
    def fetch_one(self, sql, params=()):
        with self.__cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()

    def fetch_all(self, sql, params=()):
        with self.__cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def fetch_value(self, sql, params=(), default=None):
        """First column of the first row (handy for COUNT / SUM)."""
        with self.__cursor() as cur:
            cur.execute(sql, params)
            row = cur.fetchone()
        if not row:
            return default
        value = next(iter(row.values()))
        return default if value is None else value

    def execute(self, sql, params=()):
        """Run INSERT / UPDATE / DELETE. Returns (last_insert_id, affected_rows)."""
        with self.__cursor() as cur:
            cur.execute(sql, params)
            return cur.lastrowid, cur.rowcount

    @contextmanager
    def transaction(self):
        """Several statements that must all succeed or all roll back.

        with Database.instance().transaction() as cur:
            cur.execute(...); cur.execute(...)
        """
        with self.__cursor() as cur:
            yield cur
