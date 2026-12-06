import unittest
from services.request_service import RequestService
from models.request import Request, WithdrawalRequest
from models.result import Result
from tests.fakes import (
    FakeAdmin,
    FakeDatabase,
    FakeNotifier,
    FakeStudent,
)


class TestRequestService(unittest.TestCase):
    def setUp(self):
        self.student = FakeStudent()
        self.admin = FakeAdmin()
        self.other_admin = FakeAdmin(telegram_id=2002, section="B")
        self.database = FakeDatabase(
            students=[self.student],
            admins=[self.admin, self.other_admin],
        )
        self.notifier = FakeNotifier()
        self.service = RequestService(self.database, self.notifier)

    def test_submit_withdrawal_success(self):
        result = self.service.submit(
            self.student,
            "withdrawal",
            {"reason": "Personal reason", "course_code": "MATH101"},
        )
        self.assertTrue(result.success)
        self.assertEqual(len(self.database.requests), 1)
        self.assertEqual(len(self.notifier.messages), 1)

    def test_submit_rejects_inactive_student(self):
        self.student.status = "Suspended"
        result = self.service.submit(
            self.student,
            "withdrawal",
            {"reason": "Personal reason", "course_code": "MATH101"},
        )
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Only active students can send requests.")

    def test_requests_of_returns_student_requests(self):
        self.service.submit(
            self.student,
            "complaint",
            {"reason": "Wrong grade", "category": "Academic"},
        )
        requests = self.service.requests_of(self.student)
        self.assertEqual(len(requests), 1)

    def test_pending_for_admin_sections(self):
        self.service.submit(
            self.student,
            "complaint",
            {"reason": "Wrong grade", "category": "Academic"},
        )
        pending = self.service.pending_for(self.admin)
        self.assertEqual(len(pending), 1)

    def test_review_approve_withdrawal(self):
        self.service.submit(
            self.student,
            "withdrawal",
            {"reason": "Personal reason", "course_code": "MATH101"},
        )
        request_id = next(iter(self.database.requests))

        result = self.service.review(self.admin, request_id, "approve", "Approved.")
        self.assertTrue(result.success)
        
        updated_student = self.database.get_student(self.student.student_id)
        self.assertEqual(updated_student.status, "Withdrawn")
        self.assertTrue(self.database.registrations_cancelled)

    def test_admin_cannot_review_other_sections(self):
        self.service.submit(
            self.student,
            "complaint",
            {"reason": "Wrong grade", "category": "Academic"},
        )
        request_id = next(iter(self.database.requests))
        
        # other_admin handles section "B", but student is in section "A"
        result = self.service.review(self.other_admin, request_id, "approve")
        self.assertFalse(result.success)
        self.assertEqual(result.message, "This request is not from your section.")


if __name__ == "__main__":
    unittest.main()