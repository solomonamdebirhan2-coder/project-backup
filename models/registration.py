"""Registration record model owned by Member C."""

from datetime import datetime


class Registration:
    REGISTERED = "REGISTERED"
    DROPPED = "DROPPED"


    def __init__(
        self,
        student_id,
        course_code,
        section,
        year,
        semester,
        academic_period="",
        registration_type="CURRENT"
    ):
        # Validate required identifiers
        for name, value in [
            ("Student ID", student_id),
            ("Course code", course_code),
            ("Section", section)
        ]:
            if value is None or not str(value).strip():
                raise ValueError(f"{name} cannot be empty.")

        self.student_id = str(student_id).strip().upper()
        self.course_code = str(course_code).strip().upper()
        self.section = str(section).strip().upper()

        # Validate academic placement
        try:
            self.year = int(year)
            self.semester = int(semester)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "Year and semester must be integers."
            ) from error

        if not 1 <= self.year <= 4:
            raise ValueError("Year must be between 1 and 4.")

        if self.semester not in (1, 2):
            raise ValueError("Semester must be 1 or 2.")

        # Validate registration type
        kind = str(registration_type).strip().upper()

        if kind not in ("CURRENT", "RETAKE"):
            raise ValueError(
                "Registration type must be CURRENT or RETAKE."
            )

        self.academic_period = str(academic_period or "").strip()
        self.registration_type = kind

        # Initial registration status
        self._status = self.REGISTERED

        # Timestamps
        self.created_at = datetime.now()
        self.dropped_at = None

    @property
    def enrolled(self):
        return self._enrolled


    @property
    def status(self):
        return self._status


    def is_active(self):
        return self._status == self.REGISTERED

    def drop(self):
        if not self.is_active():
            return False
        self._status = self.DROPPED
        self.dropped_at = datetime.now()
        return True

    def to_dict(self):
        return {
            "student_id": self.student_id,
            "course_code": self.course_code,
            "section": self.section,
            "year": self.year,
            "semester": self.semester,
            "academic_period": self.academic_period,
            "registration_type": self.registration_type,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "dropped_at": (
                self.dropped_at.isoformat() if self.dropped_at else None
            ),
        }



    @classmethod
    def from_dict(cls, data):
        """Rebuild a registration record from a database-style dictionary."""
        from datetime import datetime

        record = cls(
            student_id=data["student_id"],
            course_code=data["course_code"],
            section=data["section"],
            year=data["year"],
            semester=data["semester"],
            academic_period=data.get("academic_period", ""),
            registration_type=data.get("registration_type", "CURRENT"),
        )

        status = str(data.get("status", cls.REGISTERED)).upper()

        if status == cls.DROPPED:
            record.drop()
        elif status != cls.REGISTERED:
            raise ValueError(f"Unknown registration status: {status}")

        created_at = data.get("created_at")
        dropped_at = data.get("dropped_at")

        if created_at:
            record.created_at = datetime.fromisoformat(created_at)

        if dropped_at:
            record.dropped_at = datetime.fromisoformat(dropped_at)

        return record

