from flask_sqlalchemy import SQLAlchemy

# Create the db instance FIRST
db = SQLAlchemy()

# Import models AFTER db is created
from models.user import User
from models.reset_token import PasswordResetToken