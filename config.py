import os

# Flask Settings
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-random-secret-key")

# MySQL Database Settings (MySQL Server 8.0, managed with MySQL Workbench 8.0 CE)
# Change the defaults below, or set the same names as environment variables.
# Never commit your real password to GitHub.
MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "9748")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "flask_crud")
