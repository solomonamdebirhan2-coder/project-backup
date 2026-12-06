#############################
"""Course offering model owned by Member C. or solomon"""

MAX_YEAR = 4


class Course:
    """Represents one course offering in an academic section."""

    def __init__(
        self, code, title, credits, capacity, section,
        schedule="TBA", instructor="TBA", exam_date="TBA",
        assignment_due="TBA", status="OPEN", year=1,
        semester=1, coordinator="TBA", materials=None,
        description="", prerequisites=None, enrolled=0
    ):
        for name, value in [
            ("code", code), ("title", title), ("section", section)
        ]:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} cannot be empty")

        if type(credits) is not int or credits <= 0:
            raise ValueError("Credits must be a positive integer")

        if type(capacity) is not int or capacity <= 0:
            raise ValueError("Capacity must be a positive integer")

        if type(year) is not int or not 1 <= year <= MAX_YEAR:
            raise ValueError(f"Year must be 1-{MAX_YEAR}")

        if type(semester) is not int or semester not in (1, 2):
            raise ValueError("Semester must be 1 or 2")

        if status not in ("OPEN", "CLOSED"):
            raise ValueError("Status must be OPEN or CLOSED")

        if type(enrolled) is not int or not 0 <= enrolled <= capacity:
            raise ValueError("Invalid enrolled seat count")

        self.code = code.strip().upper()
        self.title = title.strip()
        self.credits = credits
        self.capacity = capacity
        self.section = section.strip().upper()
        self.year = year
        self.semester = semester
        self.schedule = schedule
        self.instructor = instructor
        self.exam_date = exam_date
        self.assignment_due = assignment_due
        self.coordinator = coordinator
        self.description = description
        self.materials = list(materials or [])
        self.prerequisites = [
            item.strip().upper() for item in (prerequisites or [])
        ]

        if self.code in self.prerequisites:
            raise ValueError("Course cannot require itself")

        self._status = status
        self._enrolled = enrolled

    def key(self):
        return f"{self.code}:{self.section}"

    def enrolled(self):
        return self._enrolled

    def status(self):
        return self._status

    def seats_left(self):
        return self.capacity - self._enrolled

    def is_open(self):
        return self._status == "OPEN"

    def has_free_seat(self):
        return self.seats_left() > 0

    def can_register(self):
        return self.is_open() and self.has_free_seat()

    def open_course(self):
        self._status = "OPEN"

    def close_course(self):
        self._status = "CLOSED"

    def enroll_one(self):
        if not self.can_register():
            raise ValueError("Course is closed or full")
        self._enrolled += 1

    def release_one(self):
        if self._enrolled == 0:
            raise ValueError("Nobody is enrolled")
        self._enrolled -= 1

    def add_material(self, material):
        if not isinstance(material, str) or not material.strip():
            raise ValueError("Material cannot be empty")

        material = material.strip()
        if material not in self.materials:
            self.materials.append(material)

    def prerequisites_met(self, completed):
        done = {item.strip().upper() for item in completed}
        return all(item in done for item in self.prerequisites)

    def to_dict(self):
        return {
            "code": self.code,
            "title": self.title,
            "credits": self.credits,
            "capacity": self.capacity,
            "section": self.section,
            "schedule": self.schedule,
            "instructor": self.instructor,
            "exam_date": self.exam_date,
            "assignment_due": self.assignment_due,
            "status": self.status() if callable(self.status) else self.status,
            "year": self.year,
            "semester": self.semester,
            "coordinator": self.coordinator,
            "materials": self.materials[:],
            "description": self.description,
            "prerequisites": self.prerequisites[:],
            "enrolled": self.enrolled()
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)

    def details(self):
        return (
            f"Code: {self.code} | {self.title}\n"
            f"Year {self.year}, Semester {self.semester}, "
            f"Section {self.section}\n"
            f"Credits: {self.credits} | Status: {self.status()}\n"
            f"Seats: {self.enrolled()}/{self.capacity} "
            f"(left: {self.seats_left()})\n"
            f"Instructor: {self.instructor}\n"
            f"Coordinator: {self.coordinator}\n"
            f"Schedule: {self.schedule}\n"
            f"Exam: {self.exam_date}\n"
            f"Assignment: {self.assignment_due}\n"
            f"Prerequisites: {', '.join(self.prerequisites) or 'None'}\n"
            f"Materials: {', '.join(self.materials) or 'None'}\n"
            f"Description: {self.description or 'N/A'}"
        )

    def __str__(self):
        return (
            f"{self.key()} - {self.title} "
            f"({self.credits} CH; {self.status()}; "
            f"{self.seats_left()} free)"
        )
