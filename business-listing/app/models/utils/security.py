import hashlib

from werkzeug.security import check_password_hash, generate_password_hash


class PasswordHasher:
    """Hashes and checks passwords. Plain passwords are never stored."""

    # Checked when an email is unknown, so that answer takes as long as a wrong password
    # and nobody can find out who has an account by timing the login page.
    __UNKNOWN_USER_HASH = generate_password_hash("no account has this password")

    @staticmethod
    def hash(plain_password):
        return generate_password_hash(plain_password)

    @staticmethod
    def verify(password_hash, plain_password):
        return check_password_hash(password_hash, plain_password)

    @classmethod
    def verify_nobody(cls, plain_password):
        check_password_hash(cls.__UNKNOWN_USER_HASH, plain_password)
        return False

    @staticmethod
    def stamp(password_hash):
        """A short value that changes whenever the password does. It does not reveal the hash."""
        return hashlib.sha256(password_hash.encode()).hexdigest()[:32]
