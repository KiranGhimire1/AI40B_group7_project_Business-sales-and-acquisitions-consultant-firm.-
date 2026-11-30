from models import db, User, PasswordResetToken
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import secrets


def get_user_by_email(email):
    """Find a user by their email address."""
    return User.query.filter_by(email=email).first()


def update_password(user, new_password):
    """Hash and update the user's password."""
    user.password = generate_password_hash(new_password)
    db.session.commit()


def create_reset_token(user):
    """Generate and store a password reset token for a user."""
    token = secrets.token_urlsafe(32)
    reset = PasswordResetToken(
        user_id=user.id,
        token=token,
        expires_at=datetime.utcnow() + __import__('datetime').timedelta(hours=1)
    )
    db.session.add(reset)
    db.session.commit()
    return token


def validate_reset_token(token):
    """Return the reset record if valid, else None."""
    reset = PasswordResetToken.query.filter_by(token=token).first()
    if reset and datetime.utcnow() < reset.expires_at:
        return reset
    return None
