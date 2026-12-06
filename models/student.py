
"""Student model owned by Member C."""


class Student:
    def __init__(
        self,
        student_id,
        full_name,
        year,
        semester,
        section,
        status="ACTIVE",
        telegram_id=None,
        department="N/A",
        gender=None,
        email=None,
        phone=None,
        completed_course_codes=None,
        retake_course_codes=None,
    ):
        if not student_id or not str(student_id).strip():
            raise ValueError("Student ID cannot be empty.")

        if not full_name or not str(full_name).strip():
            raise ValueError("Full name cannot be empty.")

        self.student_id = str(student_id).strip().upper()
        self.full_name = str(full_name).strip()
        self.year = int(year)
        self.semester = int(semester)
        self.section = str(section).strip().upper()
        self.status = str(status).strip().upper()

        self.telegram_id = telegram_id
        self.department = department or "N/A"

        self.gender = gender
        self.email = email
        self.phone = phone

        self.completed_course_codes = set(
            completed_course_codes or []
        )

        self.retake_course_codes = set(
            retake_course_codes or []
        )

    @classmethod
    def from_dict(cls, data):
        return cls(
            student_id=data["student_id"],
            full_name=data["full_name"],
            year=data["year"],
            semester=data["semester"],
            section=data["section"],
            status=data.get("status", "ACTIVE"),
            telegram_id=data.get("telegram_id"),
            department=data.get("department_name", "N/A"),
            gender=data.get("gender"),
            email=data.get("email"),
            phone=data.get("phone"),
        )
