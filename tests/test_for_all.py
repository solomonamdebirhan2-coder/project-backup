
"""Tests for Member C course, registration, and course-request behavior."""

import unittest

from models.course import Course
from models.registration import Registration
from models.request_course import MakeupRequest, ReExamRequest
from services.registration_service import RegistrationService


class MockStudent:
    """Temporary student object for Member C unit tests."""

    def __init__(
        self,
        student_id,
        full_name,
        year,
        semester,
        section,
        department="",
        max_credit=24
    ):
        self.student_id = student_id
        self.full_name = full_name
        self.year = year
        self.semester = semester
        self.section = section
        self.department = department
        self.max_credit = max_credit
        self.status = "ACTIVE"
        self.telegram_id = None


class MemberCCourseRegistrationTests(unittest.TestCase):

    def setUp(self):
        self.courses = [
            Course("AI2020", "OOP", 2, 40, "A", year=2, semester=1),
            Course("AI2010", "Fundamental AI", 3, 40, "A", year=2, semester=1),
            Course("AI2020", "OOP", 2, 40, "B", year=2, semester=1),
        ]

        self.service = RegistrationService(courses=self.courses)

        self.student = MockStudent(
            student_id="ttbr/0226/18",
            full_name="solomon",
            year=2,
            semester=1,
            section="A",
            department="AI Technology",
        )

        self.service.add_mock_student(self.student)

    def test_course_seat_capacity_and_encapsulation(self):
        course = Course("AI2061", "FUNDAMENTAL AI", 3, 1, "A")

        self.assertTrue(course.can_register())

        course.enroll_one()

        self.assertFalse(course.can_register())

        with self.assertRaises(ValueError):
            course.enroll_one()

        with self.assertRaises(AttributeError):
            course.status = "CLOSED"

        with self.assertRaises(AttributeError):
            course.enrolled = 20

        course.release_one()

        self.assertEqual(course.seats_left, 1)

    def test_course_dictionary_round_trip(self):
        course = self.courses[0]

        restored = Course.from_dict(course.to_dict())

        self.assertEqual(restored.to_dict(), course.to_dict())

    def test_register_drop_and_registration_history(self):
        registered = self.service.register(self.student, "AI2020:A")

        self.assertTrue(registered.success, registered.message)
        self.assertEqual(self.service.current_credit_total(self.student), 2)
        self.assertEqual(self.service.find_course("AI2020", "A").enrolled, 1)

        duplicate = self.service.register(self.student, "AI2020:A")

        self.assertFalse(duplicate.success)
        self.assertIn("already registered", duplicate.message.lower())

        dropped = self.service.drop(self.student, "AI2020:A")

        self.assertTrue(dropped.success, dropped.message)
        self.assertEqual(self.service.current_credit_total(self.student), 0)
        self.assertEqual(self.service.find_course("AI2020", "A").enrolled, 0)

        history = self.service.registration_history(self.student)

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].status, Registration.DROPPED)

    def test_slip_schedule_and_grades(self):
        result = self.service.register(self.student, "AI2020:A")

        self.assertTrue(result.success, result.message)

        slip = self.service.registration_slip(self.student)

        self.assertIn("REGISTRATION SLIP", slip)
        self.assertIn("AI2020", slip)

        schedule = self.service.schedule(self.student)

        self.assertIn("MY SCHEDULE", schedule)
        self.assertIn("OOP", schedule)

        self.service.add_test_grade(
            self.student.student_id, "AI2020", "A"
        )

        report = self.service.grade_report(self.student)

        self.assertIn("AI2020 - OOP: A", report)

    def test_registration_rule_messages(self):
        closed_service = RegistrationService(
            courses=self.courses,
            registration_open=False
        )

        result = closed_service.register(self.student, "AI2020:A")

        self.assertFalse(result.success)
        self.assertIn("period is closed", result.message.lower())

        other_section = self.service.register(
            self.student, "AI2020:B"
        )

        self.assertFalse(other_section.success)
        self.assertIn(
            "another student section",
            other_section.message.lower()
        )

    def test_credit_limit(self):
        courses = [
            Course("C101", "Course One", 10, 10, "A", year=1, semester=1),
            Course("C102", "Course Two", 10, 10, "A", year=1, semester=1),
        ]

        service = RegistrationService(
            courses=courses,
            credit_limit=18
        )

        student = MockStudent(
            "TEST/002", "Test Student", 1, 1, "A", max_credit=18
        )

        first = service.register(student, "C101:A")

        self.assertTrue(first.success, first.message)

        second = service.register(student, "C102:A")

        self.assertFalse(second.success)
        self.assertIn("credit limit exceeded", second.message.lower())

    def test_reexam_and_makeup_requests_require_course_history(self):
        not_registered = self.service.submit_reexam_request(
            self.student,
            "AI2020:A",
            "Missed exam",
            "Final exam"
        )

        self.assertFalse(not_registered.success)

        registered = self.service.register(self.student, "AI2020:A")

        self.assertTrue(registered.success, registered.message)

        reexam = self.service.submit_reexam_request(
            self.student,
            "AI2020:A",
            "Missed exam",
            "Final exam"
        )

        makeup = self.service.submit_makeup_request(
            self.student,
            "AI2020:A",
            "Missed assessment",
            "Assignment 1"
        )

        self.assertTrue(reexam.success, reexam.message)
        self.assertTrue(makeup.success, makeup.message)

        self.assertIsInstance(reexam.data, ReExamRequest)
        self.assertIsInstance(makeup.data, MakeupRequest)

        self.assertEqual(reexam.data.status, "PENDING")

    def test_course_request_review(self):
        registered = self.service.register(self.student, "AI2020:A")

        self.assertTrue(registered.success, registered.message)

        result = self.service.submit_reexam_request(
            self.student, "AI2020:A", "Reason"
        )

        self.assertTrue(result.success, result.message)

        request = result.data

        reviewed = self.service.review_course_request(
            request.request_id,
            "ADMIN-1",
            "APPROVE",
            "Approved for demo"
        )

        self.assertTrue(reviewed.success, reviewed.message)
        self.assertEqual(request.status, "APPROVED")

        second_review = self.service.review_course_request(
            request.request_id,
            "ADMIN-1",
            "APPROVE"
        )

        self.assertFalse(second_review.success)

    def test_registration_model_serializes_status_string(self):
        record = Registration(
            "TEST/001", "AI2020", "A", 2, 1
        )

        payload = record.to_dict()

        self.assertEqual(payload["status"], Registration.REGISTERED)
        self.assertIsInstance(payload["status"], str)

        restored = Registration.from_dict(payload)

        self.assertEqual(restored.status, Registration.REGISTERED)

    def test_registration_checklist(self):
        checklist = self.service.registration_checklist(self.student)

        self.assertIsInstance(checklist, list)

        self.assertTrue(
            any(item["item"] == "Course selection" for item in checklist)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
