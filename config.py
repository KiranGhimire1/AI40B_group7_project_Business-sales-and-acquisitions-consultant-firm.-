import os

# Flask Settings
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-random-secret-key")


MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "MY PASSWORD")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "flask_crud")
