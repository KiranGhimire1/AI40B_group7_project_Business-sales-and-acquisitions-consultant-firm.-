"""Creates the database and demo data. Run from the business-listing folder:

    python -m app.models.database.setup

It never deletes anything: a database that already has data is left as it is.
"""
import getpass
import re
import sys
from pathlib import Path

import mysql.connector
from mysql.connector import errorcode

PROJECT = Path(__file__).resolve().parents[3]
FOLDER = PROJECT / "sql"
ENV_FILE = PROJECT / ".env"


class DatabaseSetup:
    """Runs the files in the sql folder, but only the ones that are needed."""

    def __init__(self, settings):
        self.__name = settings["DB_NAME"]
        if not re.fullmatch(r"\w+", self.__name):
            raise ValueError("DB_NAME may only contain letters, numbers and _")
        self.__connection = mysql.connector.connect(
            host=settings["DB_HOST"], port=settings["DB_PORT"],
            user=settings["DB_USER"], password=settings["DB_PASSWORD"])

    def run(self):
        message = self.__set_up_core()
        tables = self.__tables()
        if "listings" in tables and self.__count("listings", "title = 'Golden Crust Bakery' AND location = 'Boston, MA'"):
            self.__run_file("move_demo_to_nepal.sql")
            message += " Demo businesses moved to Nepal."
        if {"users", "businesses", "industry_benchmarks"} <= tables and "products" not in tables:
            self.__run_file("analytics.sql")
            self.__run_file("analytics_seed.sql")
            message += " Sales, stock, ads, email and review tables added."
        if {"users", "listings", "industry_benchmarks"} <= tables:
            message += self.__add_features(tables)
        return message

    def __add_features(self, tables):
        """Runs each file in sql/features whose table is not there yet, oldest first."""
        added = []
        for file in sorted((FOLDER / "features").glob("*.sql")):
            name = file.stem.partition("_")[2]
            if self.last_table(file.read_text(encoding="utf-8")) not in tables:
                self.__run_file(f"features/{file.name}")
                added.append(name.replace("_", " "))
        return f" Added: {', '.join(added)}." if added else ""

    def __set_up_core(self):
        tables = self.__tables()
        if not tables:
            self.__run_file("schema.sql")
        elif "industry_benchmarks" not in tables or "users" not in tables:
            return (f"The database '{self.__name}' already exists but belongs to something else, "
                    "so nothing was changed. Set another DB_NAME in .env.")
        if not self.__count("users") and not self.__count("categories"):
            self.__run_file("seed.sql")
            return "Database and demo data created."
        if self.__count("industry_benchmarks", "CAST(unit AS CHAR) = 'usd'"):
            self.__run_file("convert_to_rupees.sql")
            return "Existing database updated from dollars to rupees."
        return "Database is ready."

    def close(self):
        self.__connection.close()

    def __tables(self):
        with self.__connection.cursor() as cursor:
            cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s",
                           (self.__name,))
            return {row[0] for row in cursor.fetchall()}

    def __count(self, table, condition="TRUE"):
        with self.__connection.cursor() as cursor:
            cursor.execute(f"SELECT COUNT(*) FROM `{self.__name}`.{table} WHERE {condition}")
            return cursor.fetchone()[0]

    def __run_file(self, file_name):
        sql = (FOLDER / file_name).read_text(encoding="utf-8")
        with self.__connection.cursor() as cursor:
            for statement in self.statements(sql.replace("business_listing", self.__name)):
                cursor.execute(statement)
                if cursor.with_rows:
                    cursor.fetchall()
        self.__connection.commit()

    @staticmethod
    def last_table(sql):
        """The table a feature file creates last. When it exists, the whole file has been run."""
        return re.findall(r"^CREATE TABLE (\w+)", sql, flags=re.MULTILINE)[-1]

    @staticmethod
    def statements(sql):
        """Splits a script into statements. Each one ends with ; at the end of a line."""
        without_comments = re.sub(r"^\s*--.*$", "", sql, flags=re.MULTILINE)
        parts = re.split(r";[ \t]*(?:\r?\n|$)", without_comments)
        return [part.strip() for part in parts if part.strip()]


def create_env_file():
    """Asks for the MySQL password once and keeps it in .env, which Git ignores."""
    if ENV_FILE.exists():
        return
    password = getpass.getpass("MySQL root password (nothing shows while you type): ")
    ENV_FILE.write_text(f"DB_PASSWORD={password}\n", encoding="utf-8")


def main():
    create_env_file()
    from config import Config  # imported here because it reads .env
    settings = {key: getattr(Config, key) for key in
                ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME")}
    try:
        setup = DatabaseSetup(settings)
    except mysql.connector.Error as error:
        if error.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            return "MySQL refused the password. Correct DB_PASSWORD in the .env file and try again."
        return f"Could not reach MySQL. Check that the MySQL80 service is running. ({error})"
    try:
        print(setup.run())
    except mysql.connector.Error as error:
        return f"The database could not be set up: {error}"
    finally:
        setup.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
