from models import db
# You might need to import generate_password_hash here depending on your setup

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    # add any other fields your team uses here