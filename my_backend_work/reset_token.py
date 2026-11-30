from extensions import db
from datetime import datetime, timedelta
import secrets

class PasswordResetToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    token = db.Column(db.String(128), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    otp_code = db.Column(db.String(6), nullable=True) # <--- NEW COLUMN

    @staticmethod
    def generate(user_id):
        return PasswordResetToken(
            user_id=user_id,
            token=secrets.token_urlsafe(32),
            expires_at=datetime.utcnow() + timedelta(hours=1)
        )

    def is_valid(self):
        return datetime.utcnow() < self.expires_at