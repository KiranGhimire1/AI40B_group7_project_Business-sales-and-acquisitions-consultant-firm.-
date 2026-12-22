"""Tests for splitting the SQL files into statements. They do not need MySQL."""
import unittest

from database.setup import FOLDER, DatabaseSetup


class StatementsTest(unittest.TestCase):
    def test_semicolons_inside_text_do_not_split(self):
        sql = "-- comment;\nINSERT INTO t VALUES ('one; two');\n\nSELECT 1;"
        self.assertEqual(DatabaseSetup.statements(sql), ["INSERT INTO t VALUES ('one; two')", "SELECT 1"])

    def test_every_table_is_created(self):
        statements = DatabaseSetup.statements((FOLDER / "schema.sql").read_text(encoding="utf-8"))
        self.assertEqual(sum(s.startswith("CREATE TABLE") for s in statements), 12)


if __name__ == "__main__":
    unittest.main()
