# models/__init__.py
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from models.user import User
from models.reset_token import PasswordResetToken