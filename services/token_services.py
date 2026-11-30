from flask import current_app
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature

RESET_SALT = "password-reset"
RESET_MAX_AGE = 30 * 60  # token is valid for 30 minutes


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


def create_reset_token(user_id):
    """Create a signed token that expires automatically."""
    return _serializer().dumps({"user_id": user_id}, salt=RESET_SALT)


def verify_reset_token(token, max_age=RESET_MAX_AGE):
    """Return the user_id if the token is valid, or None if it is invalid or expired."""
    if not token:
        return None
    try:
        data = _serializer().loads(token, salt=RESET_SALT, max_age=max_age)
    except (SignatureExpired, BadSignature):
        return None
    return data.get("user_id")