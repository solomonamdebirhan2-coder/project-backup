
"""Handles student Telegram account linking and verification."""

from datetime import datetime, timedelta
import sqlite3
import secrets


class AuthService:

    def __init__(self, database):
        self.database = database

    def link_account(self, telegram_id, student_id, code):
        """Verify a code and link a Telegram account."""

        student = self.database.get_student(student_id)

        if student is None:
            return False

        # Database returns a dictionary.
        if student.get("telegram_id") is not None:
            return False

        stored_code = self.database.get_verification_code(student_id)

        if stored_code is None:
            return False

        saved_code, expires_at = stored_code

        if str(code).strip() != str(saved_code):
            return False

        current_time = datetime.now()
        expiration_time = datetime.fromisoformat(expires_at)

        if current_time >= expiration_time:
            self.database.delete_verification_code(student_id)
            return False

        try:
            updated = self.database.update_student_telegram(
                student_id,
                telegram_id
            )
        except sqlite3.IntegrityError:
            return False

        if not updated:
            return False

        # A code must not be reused.
        self.database.delete_verification_code(student_id)

        return True

    def generate_verification_code(self):
        """Generate a six-digit verification code."""

        return f"{secrets.randbelow(1000000):06d}"

    def request_verification_code(self, student_id):
        """Create a temporary code for an unlinked student."""

        student = self.database.get_student(student_id)

        if student is None:
            return None

        if student.get("telegram_id") is not None:
            return None

        email = student.get("email")

        if not email:
            return None

        code = self.generate_verification_code()

        expires_at = (
            datetime.now() + timedelta(minutes=5)
        ).isoformat()

        self.database.save_verification_code(
            student_id,
            code,
            expires_at
        )

        # Returns the email and code.
        # A notifier/email service must deliver the code.
        return email, code
