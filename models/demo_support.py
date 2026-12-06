"""Temporary support models used only by the local Member C demo.

Replace MockStudent with the shared Student model from the team. The
StudentApplication flow is a local simulation until the registrar/admin and
Database/AuthService integration is available.
"""

from datetime import datetime

from config import MAX_CREDITS
from models.result import Result


class MockStudent:
    def __init__(
        self, student_id, full_name, year, semester, section,
        department="AI Technology", status="ACTIVE", max_credit=MAX_CREDITS,
        telegram_id=None, completed_course_codes=None, retake_course_codes=None
    ):
        self.student_id = student_id
        self.full_name = full_name
        self.year = year
        self.semester = semester
        self.section = section
        self.department = department
        self.status = status
        self.max_credit = max_credit
        self.telegram_id = telegram_id
        self.completed_course_codes = set(completed_course_codes or [])
        self.retake_course_codes = set(retake_course_codes or [])


class StudentApplication:
    def __init__(
        self, full_name, phone, department, requested_year, documents=None
    ):
        if not full_name or not full_name.strip():
            raise ValueError("Full name is required.")
        if not phone or not phone.strip():
            raise ValueError("Phone number is required.")
        if not department or not department.strip():
            raise ValueError("Department is required.")
        if type(requested_year) is not int or not 1 <= requested_year <= 4:
            raise ValueError("Requested year must be from 1 to 4.")

        self.application_id = (
            "APP-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
        )
        self.full_name = full_name.strip()
        self.phone = phone.strip()
        self.department = department.strip()
        self.requested_year = requested_year
        self.documents = list(documents or [])
        self.status = "PENDING"
        self.admin_note = ""
        self.issued_student_id = None
        self.created_at = datetime.now()

    def approve(self, admin_id, issued_student_id, note=""):
        if not admin_id:
            return Result(False, "Authorized admin ID is required.")
        if self.status != "PENDING":
            return Result(False, "Application has already been reviewed.")
        if not issued_student_id:
            return Result(False, "Admin must provide the issued student ID.")

        self.status = "APPROVED"
        self.issued_student_id = str(issued_student_id).strip()
        self.admin_note = note
        return Result(
            True,
            "Application approved. Student ID issued by the test admin.",
            self.issued_student_id
        )

    def reject(self, admin_id, note=""):
        if not admin_id:
            return Result(False, "Authorized admin ID is required.")
        if self.status != "PENDING":
            return Result(False, "Application has already been reviewed.")

        self.status = "REJECTED"
        self.admin_note = note
        return Result(True, "Application rejected.")
