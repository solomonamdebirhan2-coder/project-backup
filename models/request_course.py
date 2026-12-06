"""Course-related requests owned by Member C.

INTEGRATION: Member D owns the shared Request base class (expected Nov 5).
Until that class and its method contract are shared, LocalCourseRequest is a
temporary local base for testing. Do not keep a duplicate Request base in the
final integrated project. At integration, map these fields/methods to D's
Request class and make ReExamRequest/MakeupRequest inherit from that class.
"""

from datetime import datetime

from models.result import Result


class LocalCourseRequest:
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

    REQUEST_TYPE = "COURSE_REQUEST"
    PREFIX = "REQ"

    def __init__(self, student_id, course_code, reason, assessment_name=""):
        student_id = str(student_id or "").strip().upper()
        course_code = str(course_code or "").strip().upper()
        reason = str(reason or "").strip()
        assessment_name = str(assessment_name or "").strip()

        if not student_id:
            raise ValueError("Student ID is required for a course request.")
        if not course_code:
            raise ValueError("Course code is required for a course request.")
        if not reason:
            raise ValueError("A reason is required for this request.")

        self.request_id = self.PREFIX + "-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
        self.student_id = student_id
        self.course_code = course_code
        self.reason = reason
        self.assessment_name = assessment_name
        self.status = self.PENDING
        self.created_at = datetime.now()
        self.reviewed_at = None
        self.reviewer_id = None
        self.review_note = ""

    def approve(self, reviewer_id, note=""):
        return self._review(self.APPROVED, reviewer_id, note)

    def reject(self, reviewer_id, note=""):
        return self._review(self.REJECTED, reviewer_id, note)

    def _review(self, new_status, reviewer_id, note):
        reviewer_id = str(reviewer_id or "").strip()
        if not reviewer_id:
            return Result(False, "Reviewer/Admin ID is required.")
        if self.status != self.PENDING:
            return Result(False, "This request has already been reviewed.")
        self.status = new_status
        self.reviewer_id = reviewer_id
        self.review_note = str(note or "").strip()
        self.reviewed_at = datetime.now()
        return Result(True, f"{self.REQUEST_TYPE.replace('_', ' ').title()} {new_status.lower()}.", self)

    def to_dict(self):
        return {
            "request_id": self.request_id,
            "request_type": self.REQUEST_TYPE,
            "student_id": self.student_id,
            "course_code": self.course_code,
            "assessment_name": self.assessment_name,
            "reason": self.reason,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "reviewer_id": self.reviewer_id,
            "review_note": self.review_note,
        }


class ReExamRequest(LocalCourseRequest):
    """Student request for permission to sit a re-examination."""
    REQUEST_TYPE = "RE_EXAM"
    PREFIX = "REX"


class MakeupRequest(LocalCourseRequest):
    """Student request for a make-up assessment/examination."""
    REQUEST_TYPE = "MAKEUP"
    PREFIX = "MUP"
