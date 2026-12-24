"""Tests for splitting the SQL files into statements. They do not need MySQL."""
import unittest

from app.models.database.setup import FOLDER, DatabaseSetup


class StatementsTest(unittest.TestCase):
    def test_semicolons_inside_text_do_not_split(self):
        sql = "-- comment;\nINSERT INTO t VALUES ('one; two');\n\nSELECT 1;"
        self.assertEqual(DatabaseSetup.statements(sql), ["INSERT INTO t VALUES ('one; two')", "SELECT 1"])

    def test_every_table_is_created(self):
        statements = DatabaseSetup.statements((FOLDER / "schema.sql").read_text(encoding="utf-8"))
        self.assertEqual(sum(s.startswith("CREATE TABLE") for s in statements), 12)

    def test_demo_businesses_are_in_nepal(self):
        seed = (FOLDER / "seed.sql").read_text(encoding="utf-8")
        self.assertNotRegex(seed, r"'[A-Z][A-Za-z ]+, [A-Z]{2}'", "no American cities")
        self.assertNotIn("+1 ", seed)

    def test_older_databases_only_change_untouched_demo_rows(self):
        updates = DatabaseSetup.statements((FOLDER / "move_demo_to_nepal.sql").read_text(encoding="utf-8"))[1:]
        self.assertEqual(len(updates), 19)
        for update in updates:
            self.assertRegex(update, r"^UPDATE .+ WHERE id = \d+ AND .+ = '.+'$")


if __name__ == "__main__":
    unittest.main()
