"""Legacy-style local academic system used by the standalone course menu.

This preserves the original one-file prototype's curriculum, registration,
slip, schedule, and JSON persistence workflow. It is demo-only; the team
service RegistrationService remains the primary Member C integration service.
"""

import json
from pathlib import Path

from config import MAX_CREDITS, MAX_YEAR
from data.sample_courses import build_sample_courses
from models.course import Course
from services.course_catalog import courses_table


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = PROJECT_ROOT / "data" / "course_state.json"


class AcademicSystem:
    """Small standalone demo store with JSON persistence."""

    def __init__(self, courses=None, students=None):
        source_courses = courses if courses is not None else build_sample_courses()
        self.courses = {course.key: course for course in source_courses}
        self.students = students if students is not None else {}

    def student(self, student_id):
        sid = str(student_id or "").strip().upper()
        if not sid:
            raise ValueError("Student ID required")
        if sid not in self.students:
            raise ValueError("Student ID not found; create a demo profile first")
        return self.students[sid]

    def add_student(self, sid, name, year, semester, section):
        sid = str(sid or "").strip().upper()
        name = str(name or "").strip()
        section = str(section or "").strip().upper()
        if not sid or not name or sid in self.students:
            raise ValueError("Invalid or duplicate student ID/name")
        if type(year) is not int or not 1 <= year <= MAX_YEAR:
            raise ValueError(f"Year must be from 1 to {MAX_YEAR}")
        if type(semester) is not int or semester not in (1, 2):
            raise ValueError("Semester must be 1 or 2")
        if not section:
            raise ValueError("Section is required")
        self.students[sid] = {
            "name": name,
            "year": year,
            "semester": semester,
            "section": section,
            "status": "ACTIVE",
            "completed": [],
            "registrations": [],
        }

    def register(self, sid, key):
        student = self.student(sid)
        key = str(key or "").strip().upper()
        course = self.courses.get(key)
        if course is None:
            raise ValueError("Course offering not found (use CODE:SECTION)")
        if student["status"] != "ACTIVE":
            raise ValueError("Student is not active")
        if (course.year, course.semester) != (student["year"], student["semester"]):
            raise ValueError("Course is outside your academic year/semester")
        if course.section != student["section"]:
            raise ValueError("Course belongs to another section")
        if any(self.courses[registered].code == course.code
               for registered in student["registrations"]):
            raise ValueError("Already registered for this subject")
        if not course.prerequisites_met(student["completed"]):
            raise ValueError("Missing prerequisite course(s)")
        total = self.total_registered(sid)
        if total + course.credits > MAX_CREDITS:
            raise ValueError(f"Registration exceeds {MAX_CREDITS} credit hours")

        # Course.enroll_one raises ValueError if closed/full.
        course.enroll_one()
        student["registrations"].append(key)
        return (
            f"Registered: {course.title} ({course.credits} CH). "
            f"Total: {self.total_registered(sid)} CH"
        )

    def drop(self, sid, key):
        student = self.student(sid)
        key = str(key or "").strip().upper()
        if student["status"] != "ACTIVE":
            raise ValueError("Student is not active")
        if key not in student["registrations"]:
            raise ValueError("You are not registered for this offering")
        self.courses[key].release_one()
        student["registrations"].remove(key)
        return f"Dropped {key}. Total: {self.total_registered(sid)} CH"

    def total_registered(self, sid):
        student = self.student(sid)
        return sum(self.courses[key].credits for key in student["registrations"])

    def slip(self, sid):
        student = self.student(sid)
        selected = [self.courses[key] for key in student["registrations"]]
        return (
            f"REGISTRATION SLIP\nID: {sid.upper()} | Name: {student['name']}\n"
            f"Year {student['year']} / Semester {student['semester']} / Section {student['section']}\n"
            + (courses_table(selected) if selected else "No registered courses")
            + f"\nRegistered credits: {self.total_registered(sid)}/{MAX_CREDITS}"
        )

    def schedule(self, sid):
        student = self.student(sid)
        selected = [self.courses[key] for key in student["registrations"]]
        if not selected:
            return "No registered schedule"
        lines = [f"{course.schedule}: {course.code} {course.title} ({course.section})"
                 for course in selected]
        return "MY SCHEDULE\n" + "\n".join(lines)

    def save(self, path=DATA_FILE):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "courses": [course.to_dict() for course in self.courses.values()],
            "students": self.students,
        }
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        temporary_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temporary_path.replace(path)

    @classmethod
    def load(cls, path=DATA_FILE):
        path = Path(path)
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "courses" not in data or "students" not in data:
            raise ValueError("Saved data must contain 'courses' and 'students'")
        system = cls(
            [Course.from_dict(item) for item in data["courses"]],
            data["students"],
        )
        if len(system.courses) != len(data["courses"]):
            raise ValueError("Duplicate course offerings in saved data")

        expected_counts = {key: 0 for key in system.courses}
        for sid, student in system.students.items():
            registrations = student.get("registrations", [])
            if len(registrations) != len(set(registrations)):
                raise ValueError(f"Duplicate registrations for {sid}")
            for key in registrations:
                if key not in expected_counts:
                    raise ValueError(f"Unknown offering {key} for {sid}")
                expected_counts[key] += 1
        for key, count in expected_counts.items():
            if system.courses[key].enrolled != count:
                raise ValueError(f"Seat count inconsistent for {key}")
        return system
