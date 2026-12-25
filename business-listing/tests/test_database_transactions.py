"""Regression tests for database transaction commit and rollback behaviour."""
import unittest
from unittest.mock import patch

import mysql.connector

from app.models.database.connection import Database


class FakeCursor:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self):
        self.commits = 0
        self.rollbacks = 0
        self.closed = False
        self.created_cursor = None

    def cursor(self, dictionary=False):
        self.created_cursor = FakeCursor()
        return self.created_cursor

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


class FakePool:
    def __init__(self, connection):
        self.connection = connection

    def get_connection(self):
        return self.connection


class DatabaseTransactionTest(unittest.TestCase):
    def setUp(self):
        self.database = Database({
            "DB_HOST": "localhost",
            "DB_PORT": 3306,
            "DB_USER": "test",
            "DB_PASSWORD": "test",
            "DB_NAME": "test",
            "DB_POOL_SIZE": 1,
        })
        self.connection = FakeConnection()
        self.pool = FakePool(self.connection)
        self.pool_patch = patch.object(
            self.database, "_Database__get_pool", return_value=self.pool
        )
        self.pool_patch.start()
        self.addCleanup(self.pool_patch.stop)

    def test_successful_transaction_commits(self):
        with self.database.transaction():
            pass

        self.assertEqual(self.connection.commits, 1)
        self.assertEqual(self.connection.rollbacks, 0)

    def test_python_exception_rolls_back_and_propagates(self):
        with self.assertRaisesRegex(RuntimeError, "unexpected failure"):
            with self.database.transaction():
                raise RuntimeError("unexpected failure")

        self.assertEqual(self.connection.commits, 0)
        self.assertEqual(self.connection.rollbacks, 1)

    def test_mysql_exception_rolls_back_and_propagates(self):
        with self.assertRaises(mysql.connector.Error):
            with self.database.transaction():
                raise mysql.connector.Error("database failure")

        self.assertEqual(self.connection.commits, 0)
        self.assertEqual(self.connection.rollbacks, 1)

    def test_transaction_always_releases_resources(self):
        with self.assertRaises(RuntimeError):
            with self.database.transaction():
                raise RuntimeError("failure")

        self.assertTrue(self.connection.created_cursor.closed)
        self.assertTrue(self.connection.closed)


if __name__ == "__main__":
    unittest.main()
