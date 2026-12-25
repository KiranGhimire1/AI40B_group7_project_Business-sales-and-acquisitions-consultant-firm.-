
import unittest
from unittest.mock import Mock, patch

import mysql.connector
from mysql.connector import errorcode

from app.models.user import User, EmailAlreadyUsed
from app.models.utils.security import PasswordHasher


class UserModelTest(unittest.TestCase):
    def setUp(self):
        self.user = User(
            record_id=7,
            full_name="Kiran Ghimire",
            email="kiran@example.com",
            password_hash="stored-hash",
            role="seller",
            phone="9800000000",
            company="Bizznalatics",
            job_title="Founder",
            bio="Business consultant",
            created_at="created",
            updated_at="updated",
        )
        self.db = Mock()

    def test_properties_return_account_details(self):
        self.assertEqual(self.user.id, 7)
        self.assertEqual(self.user.full_name, "Kiran Ghimire")
        self.assertEqual(self.user.first_name, "Kiran")
        self.assertEqual(self.user.email, "kiran@example.com")
        self.assertEqual(self.user.role, "seller")
        self.assertEqual(self.user.phone, "9800000000")
        self.assertEqual(self.user.company, "Bizznalatics")
        self.assertEqual(self.user.job_title, "Founder")
        self.assertEqual(self.user.bio, "Business consultant")
        self.assertEqual(self.user.created_at, "created")
        self.assertEqual(self.user._updated_at, "updated")

    def test_initials_use_first_two_name_parts(self):
        self.assertEqual(self.user.initials, "KG")

    def test_initials_handle_single_name(self):
        user = User(full_name="kiran")
        self.assertEqual(user.initials, "K")

    def test_initials_handle_empty_name(self):
        user = User(full_name="")
        self.assertEqual(user.initials, "?")

    def test_first_name_handles_empty_name(self):
        user = User(full_name="")
        self.assertEqual(user.first_name, "")

    def test_role_labels_cover_known_and_unknown_roles(self):
        self.assertEqual(User(role="seller").role_label, "Seller")
        self.assertEqual(User(role="buyer").role_label, "Buyer")
        self.assertEqual(User(role="consultant").role_label, "Consultant")
        self.assertEqual(User(role="admin").role_label, "Admin")

    def test_optional_profile_properties_return_empty_strings(self):
        user = User()
        self.assertEqual(user.phone, "")
        self.assertEqual(user.company, "")
        self.assertEqual(user.job_title, "")
        self.assertEqual(user.bio, "")

    def test_completeness_counts_populated_profile_fields(self):
        self.assertEqual(self.user.completeness, 100)

    def test_completeness_for_empty_profile_is_zero(self):
        self.assertEqual(User().completeness, 0)

    def test_completeness_rounds_percentage(self):
        user = User(
            full_name="Kiran",
            email="kiran@example.com",
            phone="9800000000",
            company=None,
            job_title=None,
            bio=None,
        )
        self.assertEqual(user.completeness, 50)

    def test_to_dict_excludes_password_hash(self):
        result = self.user.to_dict()

        self.assertEqual(result["id"], 7)
        self.assertEqual(result["full_name"], "Kiran Ghimire")
        self.assertEqual(result["email"], "kiran@example.com")
        self.assertEqual(result["role"], "seller")
        self.assertEqual(result["role_label"], "Seller")
        self.assertEqual(result["initials"], "KG")
        self.assertEqual(result["completeness"], 100)
        self.assertNotIn("password", result)
        self.assertNotIn("password_hash", result)

    def test_password_hash_is_name_mangled(self):
        self.assertFalse(hasattr(self.user, "__password_hash"))
        self.assertTrue(hasattr(self.user, "_User__password_hash"))

    def test_verify_password_delegates_to_password_hasher(self):
        with patch.object(PasswordHasher, "verify", return_value=True) as verify:
            self.assertTrue(self.user.verify_password("correct-password"))

        verify.assert_called_once_with("stored-hash", "correct-password")

    def test_login_stamp_uses_current_password_hash(self):
        with patch.object(PasswordHasher, "stamp", return_value="stamp-123") as stamp:
            self.assertEqual(self.user.login_stamp, "stamp-123")

        stamp.assert_called_once_with("stored-hash")

    @patch.object(User, "_db")
    def test_update_profile_trims_values_and_updates_object(self, db):
        db.return_value = self.db

        self.user.update_profile({
            "full_name": "  Updated Name  ",
            "role": "buyer",
            "phone": "  9811111111 ",
            "company": "  New Company ",
            "job_title": "  Manager ",
            "bio": "  Updated biography ",
        })

        self.db.execute.assert_called_once_with(
            "UPDATE users SET full_name=%s, role=%s, phone=%s, company=%s, job_title=%s, bio=%s "
            "WHERE id=%s",
            (
                "Updated Name",
                "buyer",
                "9811111111",
                "New Company",
                "Manager",
                "Updated biography",
                7,
            ),
        )

        self.assertEqual(self.user.full_name, "Updated Name")
        self.assertEqual(self.user.role, "buyer")
        self.assertEqual(self.user.phone, "9811111111")
        self.assertEqual(self.user.company, "New Company")
        self.assertEqual(self.user.job_title, "Manager")
        self.assertEqual(self.user.bio, "Updated biography")

    @patch.object(User, "_db")
    def test_update_profile_converts_blank_optional_values_to_none(self, db):
        db.return_value = self.db

        self.user.update_profile({
            "full_name": "  Updated Name ",
            "phone": " ",
            "company": "",
            "job_title": " ",
            "bio": "",
        })

        args = self.db.execute.call_args.args[1]
        self.assertEqual(args, (
            "Updated Name",
            "seller",
            None,
            None,
            None,
            None,
            7,
        ))

        self.assertEqual(self.user.phone, "")
        self.assertEqual(self.user.company, "")
        self.assertEqual(self.user.job_title, "")
        self.assertEqual(self.user.bio, "")

    @patch.object(User, "_db")
    def test_change_password_hashes_and_persists_new_password(self, db):
        db.return_value = self.db

        with patch.object(PasswordHasher, "hash", return_value="new-hash") as hash_password:
            self.user.change_password("new-password")

        hash_password.assert_called_once_with("new-password")
        self.db.execute.assert_called_once_with(
            "UPDATE users SET password_hash=%s WHERE id=%s",
            ("new-hash", 7),
        )
        self.assertEqual(self.user._User__password_hash, "new-hash")

    @patch.object(User, "_db")
    def test_from_row_maps_database_fields(self, db):
        row = {
            "id": 9,
            "full_name": "Test Person",
            "email": "test@example.com",
            "password_hash": "hash",
            "role": "buyer",
            "phone": None,
            "company": None,
            "job_title": None,
            "bio": None,
            "created_at": "created",
            "updated_at": "updated",
        }

        user = User.from_row(row)

        self.assertEqual(user.id, 9)
        self.assertEqual(user.full_name, "Test Person")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.role, "buyer")
        self.assertEqual(user._User__password_hash, "hash")
        self.assertIsNone(user._phone)
        self.assertIsNone(user._company)

    @patch.object(User, "_db")
    def test_find_by_email_normalizes_email(self, db):
        db.return_value = self.db
        self.db.fetch_one.return_value = None

        result = User.find_by_email("  KIRAN@EXAMPLE.COM ")

        self.assertIsNone(result)
        self.db.fetch_one.assert_called_once_with(
            "SELECT * FROM users WHERE email = %s",
            ("kiran@example.com",),
        )

    @patch.object(User, "_db")
    def test_find_by_email_returns_user_when_found(self, db):
        db.return_value = self.db
        row = {
            "id": 3,
            "full_name": "Found User",
            "email": "found@example.com",
            "password_hash": "hash",
            "role": "buyer",
            "phone": None,
            "company": None,
            "job_title": None,
            "bio": None,
            "created_at": None,
            "updated_at": None,
        }
        self.db.fetch_one.return_value = row

        result = User.find_by_email("found@example.com")

        self.assertIsInstance(result, User)
        self.assertEqual(result.id, 3)

    @patch.object(User, "_db")
    def test_create_normalizes_email_and_name(self, db):
        db.return_value = self.db
        self.db.execute.return_value = (12, None)
        created_user = User(record_id=12, full_name="New User")

        with patch.object(PasswordHasher, "hash", return_value="hashed-password") as hash_password:
            with patch.object(User, "find_by_id", return_value=created_user) as find_user:
                result = User.create(
                    "  New User  ",
                    " NEW@EXAMPLE.COM ",
                    "plain-password",
                )

        hash_password.assert_called_once_with("plain-password")
        self.db.execute.assert_called_once_with(
            "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
            ("New User", "new@example.com", "hashed-password", "buyer"),
        )
        find_user.assert_called_once_with(12)
        self.assertIs(result, created_user)

    @patch.object(User, "_db")
    def test_create_preserves_explicit_role(self, db):
        db.return_value = self.db
        self.db.execute.return_value = (15, None)

        with patch.object(PasswordHasher, "hash", return_value="hash"):
            with patch.object(User, "find_by_id", return_value=None):
                User.create("Consultant", "CONSULTANT@example.com", "password", "consultant")

        self.assertEqual(
            self.db.execute.call_args.args[1],
            ("Consultant", "consultant@example.com", "hash", "consultant"),
        )

    @patch.object(User, "_db")
    def test_create_translates_duplicate_email_error(self, db):
        db.return_value = self.db
        database_error = mysql.connector.IntegrityError(
            msg="Duplicate email",
            errno=errorcode.ER_DUP_ENTRY,
        )
        self.db.execute.side_effect = database_error

        with patch.object(PasswordHasher, "hash", return_value="hash"):
            with self.assertRaises(EmailAlreadyUsed) as context:
                User.create("Existing User", " EXISTING@example.com ", "password")

        self.assertEqual(str(context.exception), "existing@example.com")
        self.assertIs(context.exception.__cause__, database_error)

    @patch.object(User, "_db")
    def test_create_reraises_other_integrity_errors(self, db):
        db.return_value = self.db
        database_error = mysql.connector.IntegrityError(
            msg="Other integrity error",
            errno=errorcode.ER_NO_REFERENCED_ROW_2,
        )
        self.db.execute.side_effect = database_error

        with patch.object(PasswordHasher, "hash", return_value="hash"):
            with self.assertRaises(mysql.connector.IntegrityError) as context:
                User.create("Test User", "test@example.com", "password")

        self.assertIs(context.exception, database_error)


if __name__ == "__main__":
    unittest.main()
