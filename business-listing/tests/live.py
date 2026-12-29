"""Tests against a real, temporary MySQL database. Skipped when MySQL cannot be reached.

The database is made by the same setup as the app's, has its own name and is dropped at the end.
"""
import atexit
import os
import re
import unittest

import mysql.connector

from app import create_app
from app.models import User
from app.models.database import Database
from app.models.database.setup import DatabaseSetup
from config import Config

NAME = f"bizznalatics_test_{os.getpid()}"
PEOPLE = {"seller": "jonathan", "sarah": "sarah", "buyer": "michael", "consultant": "priya", "admin": "admin"}


class TestConfig(Config):
    DB_NAME = NAME
    TESTING = True
    DB_POOL_SIZE = 2
    PROPAGATE_EXCEPTIONS = False


def connect():
    return mysql.connector.connect(host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER,
                                   password=Config.DB_PASSWORD)


def drop():
    connection = connect()
    connection.cursor().execute(f"DROP DATABASE IF EXISTS {NAME}")
    connection.close()


def set_up():
    setup = DatabaseSetup({key: getattr(TestConfig, key) for key in dir(TestConfig) if key.startswith("DB_")})
    try:
        return setup.run()
    finally:
        setup.close()


class LiveCase(unittest.TestCase):
    """Gives each test the app, and a signed-in browser for any of the demo people."""

    ready = None

    @classmethod
    def setUpClass(cls):
        if LiveCase.ready is None:
            try:
                connect().close()
            except mysql.connector.Error as error:
                LiveCase.ready = False
                raise unittest.SkipTest("MySQL is not available") from error
            atexit.register(drop)
            drop()
            set_up()
            LiveCase.ready = True
        if not LiveCase.ready:
            raise unittest.SkipTest("MySQL is not available")
        cls.app = create_app(TestConfig)

    def setUp(self):
        Database.initialize(self.app.config)
        self.db = Database.instance()

    @staticmethod
    def person(who):
        return User.find_by_email(f"{PEOPLE[who]}@bizznalatics.com")

    def browser(self, who=None):
        """A browser that is signed in as one of PEOPLE, or not signed in."""
        client = Browser(self.app.test_client())
        if who:
            user = self.person(who)
            with client.client.session_transaction() as session:
                session.update(user_id=user.id, login_stamp=user.login_stamp, run=self.app.config["RUN_ID"])
        return client


class Browser:
    """Opens pages and sends forms with the security token already filled in."""

    def __init__(self, client):
        self.client = client

    def get(self, address, status=200):
        reply = self.client.get(address)
        assert reply.status_code == status, f"GET {address}: {reply.status_code}, expected {status}"
        return reply.get_data(as_text=True)

    def post(self, address, status=302, token=True, **form):
        """Sends a form. Returns the page, or the address when it leads to another page."""
        if token:
            form["csrf_token"] = self.token()
        reply = self.client.post(address, data=form, content_type="multipart/form-data")
        assert reply.status_code == status, (f"POST {address}: {reply.status_code}, expected {status}\n"
                                             + re.sub(r"<[^>]+>|\s+", " ", reply.get_data(as_text=True))[-600:])
        return reply.headers["Location"] if status == 302 else reply.get_data(as_text=True)

    def token(self):
        with self.client.session_transaction() as session:
            session.setdefault("csrf", "t" * 32)
            return session["csrf"]
