from werkzeug.security import check_password_hash, generate_password_hash


class PasswordHasher:
    """Hashes and checks passwords. Plain passwords are never stored."""

    @staticmethod
    def hash(plain_password):
        return generate_password_hash(plain_password)

    @staticmethod
    def verify(password_hash, plain_password):
        return check_password_hash(password_hash, plain_password)
