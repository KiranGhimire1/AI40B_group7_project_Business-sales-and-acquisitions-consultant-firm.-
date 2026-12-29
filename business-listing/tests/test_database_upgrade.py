"""A database from before the new features gets their tables, and everything in it stays."""
from unittest.mock import patch

from tests.live import NAME, LiveCase, connect, drop, set_up


class UpgradeTest(LiveCase):
    def tearDown(self):
        LiveCase.ready = None  # the next test makes a fresh database

    def query(self, sql):
        connection = connect()
        cursor = connection.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall() if cursor.with_rows else None
        connection.commit()
        connection.close()
        return rows

    def make_older(self):
        """The database as it was before the files in sql/features."""
        drop()
        with self.features_hidden():
            self.assertIn("created", set_up())

    @staticmethod
    def features_hidden():
        return patch("app.models.database.setup.DatabaseSetup._DatabaseSetup__add_features", return_value="")

    def test_new_tables_are_added_and_old_rows_stay(self):
        self.make_older()
        self.query(f"UPDATE {NAME}.users SET full_name = 'Changed By Me' WHERE id = 1")
        before = self.query(f"SELECT COUNT(*) FROM {NAME}.listings")
        self.assertIn("Added: accounts", set_up())
        self.assertEqual(self.query(f"SELECT full_name FROM {NAME}.users WHERE id = 1"), [("Changed By Me",)])
        self.assertEqual(self.query(f"SELECT COUNT(*) FROM {NAME}.listings"), before)
        for browser in (self.browser("seller"), self.browser("admin")):
            for address in ("/dashboard", "/listings", "/deals", "/payments", "/consultants", "/notifications"):
                browser.get(address)

    def test_running_it_again_changes_nothing(self):
        self.make_older()
        set_up()
        self.assertEqual(set_up(), "Database is ready.")
