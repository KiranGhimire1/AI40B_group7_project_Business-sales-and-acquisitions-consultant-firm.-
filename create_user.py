from app import app
from extensions import db
from models import User
from werkzeug.security import generate_password_hash

with app.app_context():
    existing_user = User.query.filter_by(email='test@example.com').first()
    if not existing_user:
        new_user = User(
            email='test@example.com',
            password=generate_password_hash('oldpassword123')
        )
        db.session.add(new_user)
        db.session.commit()
        print("SUCCESS: Test user created!")
    else:
        print("User already exists.")
        