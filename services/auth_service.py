
from datetime import datetime, timedelta
import logging
import secrets
import sqlite3


logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, database):
        self.database = database
        self.last_status = "Authentication service ready"

    def _set_status(self, message, level="info"):
        self.last_status = message

        if level == "error":
            logger.error(message)
        elif level == "warning":
            logger.warning(message)
        else:
            logger.info(message)

    def generate_verification_code(self):
        return f"{secrets.randbelow(1000000):06d}"

    def request_verification_code(self, student_id):
        if not isinstance(student_id, str) or not student_id.strip():
            self._set_status(
                "Invalid student ID.",
                "warning"
            )
            return None

        student_id = student_id.strip()

        try:
            student = self.database.get_student(student_id)

            if student is None:
                self._set_status(
                    "Student account was not found.",
                    "warning"
                )
                return None

            if not getattr(student, "full_name", None):
                self._set_status(
                    "Student name is missing.",
                    "warning"
                )
                return None

            if student.telegram_id is not None:
                self._set_status(
                    "Student account is already linked.",
                    "warning"
                )
                return None

            email = getattr(student, "email", None)

            if not isinstance(email, str) or not email.strip():
                self._set_status(
                    "Student email address is missing or invalid.",
                    "warning"
                )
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

            self._set_status(
                "Verification code generated and saved successfully."
            )

            return email.strip(), code

        except sqlite3.Error:
            self._set_status(
                "Database error while requesting verification code.",
                "error"
            )
            return None

    def link_account(self, telegram_id, student_id, code):
        if type(telegram_id) is not int or telegram_id <= 0:
            self._set_status(
                "Invalid Telegram ID.",
                "warning"
            )
            return False

        if not isinstance(student_id, str) or not student_id.strip():
            self._set_status(
                "Invalid student ID.",
                "warning"
            )
            return False

        if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
            self._set_status(
                "Verification code must contain exactly six digits.",
                "warning"
            )
            return False

        student_id = student_id.strip()

        try:
            student = self.database.get_student(student_id)

            if student is None:
                self._set_status(
                    "Student account was not found.",
                    "warning"
                )
                return False

            if student.telegram_id is not None:
                self._set_status(
                    "Student account is already linked.",
                    "warning"
                )
                return False

            stored_code = self.database.get_verification_code(
                student_id
            )

            if stored_code is None:
                self._set_status(
                    "No verification code was found.",
                    "warning"
                )
                return False

            saved_code, expires_at = stored_code

            if not secrets.compare_digest(code, saved_code):
                self._set_status(
                    "Incorrect verification code.",
                    "warning"
                )
                return False

            try:
                expiration_time = datetime.fromisoformat(expires_at)
            except (TypeError, ValueError):
                self._set_status(
                    "Stored verification code has an invalid expiration date.",
                    "error"
                )
                return False

            if datetime.now() >= expiration_time:
                self._set_status(
                    "Verification code has expired.",
                    "warning"
                )
                return False

            updated = self.database.update_student_telegram(
                student_id,
                telegram_id
            )

            if not updated:
                self._set_status(
                    "Student Telegram account could not be updated.",
                    "warning"
                )
                return False

            try:
                self.database.delete_verification_code(student_id)
            except sqlite3.Error:
                self._set_status(
                    "Account linked, but verification code cleanup failed.",
                    "error"
                )
                return True

            self._set_status(
                "Student account linked successfully."
            )
            return True

        except sqlite3.IntegrityError:
            self._set_status(
                "Telegram ID is already linked to another student.",
                "warning"
            )
            return False

        except sqlite3.Error:
            self._set_status(
                "Database error while linking student account.",
                "error"
            )
            return False

    def unlink_account(self, telegram_id):
        if type(telegram_id) is not int or telegram_id <= 0:
            self._set_status(
                "Invalid Telegram ID.",
                "warning"
            )
            return False

        try:
            student = self.database.get_student_by_telegram(
                telegram_id
            )

            if student is None:
                self._set_status(
                    "No student account is linked to this Telegram ID.",
                    "warning"
                )
                return False

            updated = self.database.update_student_telegram(
                student.student_id,
                None
            )

            if not updated:
                self._set_status(
                    "Student account could not be unlinked.",
                    "warning"
                )
                return False

            self._set_status(
                "Student account unlinked successfully."
            )
            return True

        except sqlite3.Error:
            self._set_status(
                "Database error while unlinking student account.",
                "error"
            )
            return False
