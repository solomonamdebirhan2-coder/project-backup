"""models/request.py  (Member D)

Request is an ABSTRACT class: Request(...) can never be created directly.
Concrete types: WithdrawalRequest, ComplaintRequest (C adds ReExam, Makeup).

OOP shown here:
  Abstraction   - Request is an ABC with abstract validate() and summary()
  Inheritance   - WithdrawalRequest and ComplaintRequest extend Request
  Encapsulation - _status and _history are private; status changes ONLY through
                  start_review / approve / reject / request_information /
                  record_student_information
  Polymorphism  - every type has its own validate(), summary(), extra fields
  Composition   - a Request owns one RequestHistory object
"""
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from models.result import Result


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _clean(value):
    """None -> '', anything else -> stripped text."""
    return "" if value is None else str(value).strip()


# ---------------------------------------------------------------------------
class RequestHistory:
    """Append-only list of events for ONE request (who, when, what, note)."""

    def __init__(self, events=None):
        self._events = [dict(e) for e in (events or [])]

    def add_event(self, action, actor, note=""):
        event = {
            "action": str(action),
            "actor": str(actor),
            "note": _clean(note),
            "timestamp": _now(),
        }
        self._events.append(event)

    def get_events(self):
        """Copies, so callers cannot change stored history."""
        return tuple(dict(e) for e in self._events)

    def to_records(self):
        return [dict(e) for e in self._events]

    @classmethod
    def from_records(cls, records):
        return cls(events=records)

    def __len__(self):
        return len(self._events)


# ---------------------------------------------------------------------------
class Request(ABC):
    """Abstract parent of every request type."""

    # Status names. Always use these constants, never type the strings by hand.
    PENDING = "PENDING"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    NEEDS_INFO = "NEEDS_INFO"

    # Which status may follow which. Anything else is refused.
    ALLOWED_TRANSITIONS = {
        PENDING: {UNDER_REVIEW},
        UNDER_REVIEW: {APPROVED, REJECTED, NEEDS_INFO},
        NEEDS_INFO: {PENDING},        # student answers, goes back to the queue
        APPROVED: set(),              # final
        REJECTED: set(),              # final
    }

    request_type = "abstract"         # each child overrides (saving + routing)
    label = "Request"                 # each child overrides (shown to people)

    def __init__(self, student_id, section, reason, request_id=None, created_at=None):
        # The constructor ONLY stores values. Checking is done in validate(),
        # so a blank message never crashes the bot.
        self.request_id = request_id or uuid4().hex[:8]
        self.student_id = _clean(student_id)
        self.section = _clean(section)
        self.reason = _clean(reason)
        self.created_at = created_at or _now()
        self.updated_at = self.created_at

        self._status = self.PENDING
        self._history = RequestHistory()          # composition
        self._history.add_event("SUBMITTED", self.student_id or "student",
                                "Request submitted by student.")

    # ----- read-only access (encapsulation) --------------------------------
    @property
    def status(self):
        return self._status

    @property
    def history(self):
        return self._history.get_events()

    @property
    def is_open(self):
        return self._status not in (self.APPROVED, self.REJECTED)

    # ----- each child MUST write these (abstraction + polymorphism) --------
    @abstractmethod
    def validate(self):
        """Return Result(True, 'OK') or Result(False, 'one clear sentence')."""

    @abstractmethod
    def summary(self):
        """ONE short line for the admin pending list."""

    @abstractmethod
    def details(self):
        """Full multi-line text for the review screen and My Requests."""

    def _extra_fields(self):
        """Child-specific fields to save. Override when the child has any."""
        return {}

    @classmethod
    def _extra_from_record(cls, record):
        """Child-specific constructor arguments when loading. Override too."""
        return {}

    def _validate_common(self):
        """Checks shared by all types. Returns a failing Result or None."""
        if not self.student_id:
            return Result(False, "Student id is missing.")
        if not self.section:
            return Result(False, "Your section is missing, so the request cannot be routed.")
        return None

    # ----- the ONLY ways to change the status ------------------------------
    def _change_status(self, new_status, actor, note=""):
        allowed = self.ALLOWED_TRANSITIONS.get(self._status, set())
        if new_status not in allowed:
            return Result(False, f"Cannot change status from {self._status} to {new_status}.")
        old = self._status
        self._status = new_status
        self.updated_at = _now()
        self._history.add_event(f"STATUS_CHANGED:{old}->{new_status}", actor, note)
        return Result(True, f"Status is now {new_status}.")

    def start_review(self, admin_id):
        return self._change_status(self.UNDER_REVIEW, admin_id, "Admin started review.")

    def approve(self, admin_id, note=""):
        return self._change_status(self.APPROVED, admin_id, note)

    def reject(self, admin_id, note):
        if not _clean(note):
            return Result(False, "A reason is required to reject a request.")
        return self._change_status(self.REJECTED, admin_id, note)

    def request_information(self, admin_id, note):
        if not _clean(note):
            return Result(False, "Write what information you need from the student.")
        return self._change_status(self.NEEDS_INFO, admin_id, note)

    def record_student_information(self, student_id, information):
        """Student answers an admin's question; request returns to PENDING."""
        if str(student_id) != self.student_id:
            return Result(False, "This request belongs to another student.")
        if self._status != self.NEEDS_INFO:
            return Result(False, "No information was requested for this request.")
        if not _clean(information):
            return Result(False, "Please write the information the admin asked for.")
        self._history.add_event("STUDENT_PROVIDED_INFORMATION", student_id, information)
        return self._change_status(self.PENDING, student_id,
                                   "Student supplied the requested information.")

    # ----- saving and loading (used by Member B's Database) ----------------
    def to_record(self):
        record = {
            "request_id": self.request_id,
            "request_type": self.request_type,
            "student_id": self.student_id,
            "section": self.section,
            "reason": self.reason,
            "status": self._status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "history": self._history.to_records(),
        }
        record.update(self._extra_fields())
        return record

    @classmethod
    def from_record(cls, record):
        """Rebuild one request (of the class this is called on) from a record."""
        request = cls(
            student_id=record["student_id"],
            section=record["section"],
            reason=record["reason"],
            request_id=record.get("request_id"),
            created_at=record.get("created_at"),
            **cls._extra_from_record(record),
        )
        status = record.get("status", cls.PENDING)
        if status not in cls.ALLOWED_TRANSITIONS:
            raise ValueError(f"Invalid stored request status: {status!r}")
        request._status = status
        request.updated_at = record.get("updated_at") or request.created_at
        request._history = RequestHistory.from_records(record.get("history", []))
        return request


# ---------------------------------------------------------------------------
class WithdrawalRequest(Request):
    """Student asks to withdraw from the institute (whole student, not one course).

    If approved, RequestService sets the student to Withdrawn and cancels all
    registrations. Dropping ONE course is Member C's drop feature, not this.
    """

    request_type = "withdrawal"
    label = "Withdrawal"

    def validate(self):
        problem = self._validate_common()
        if problem:
            return problem
        if len(self.reason) < 10:
            return Result(False, "Please write a reason of at least 10 characters.")
        return Result(True, "OK")

    def summary(self):
        return f"Withdrawal · student {self.student_id} · {self._status}"

    def details(self):
        return (
            f"Withdrawal request {self.request_id}\n"
            f"Student: {self.student_id}\n"
            f"Section: {self.section}\n"
            f"Reason: {self.reason}\n"
            f"Status: {self._status}"
        )


class ComplaintRequest(Request):
    """Student complaint about an academic or administrative issue."""

    request_type = "complaint"
    label = "Complaint"

    def __init__(self, student_id, section, reason, category,
                 request_id=None, created_at=None):
        super().__init__(student_id, section, reason, request_id, created_at)
        self.category = _clean(category)

    def validate(self):
        problem = self._validate_common()
        if problem:
            return problem
        if not self.category:
            return Result(False, "Please choose a complaint category.")
        if len(self.reason) < 10:
            return Result(False, "Please describe the problem (at least 10 characters).")
        return Result(True, "OK")

    def summary(self):
        return f"Complaint · student {self.student_id} · {self.category} · {self._status}"

    def details(self):
        return (
            f"Complaint request {self.request_id}\n"
            f"Student: {self.student_id}\n"
            f"Section: {self.section}\n"
            f"Category: {self.category}\n"
            f"Details: {self.reason}\n"
            f"Status: {self._status}"
        )

    def _extra_fields(self):
        return {"category": self.category}

    @classmethod
    def _extra_from_record(cls, record):
        return {"category": record.get("category")}

class ReExamRequest(Request):
    """Student asks for a re-examination."""

    request_type = "re_exam"
    label = "Re-Examination"

    def validate(self):
        problem = self._validate_common()
        if problem:
            return problem
        if len(self.reason) < 10:
            return Result(False, "Please write a reason of at least 10 characters.")
        return Result(True, "OK")

    def summary(self):
        return f"Re-Exam · student {self.student_id} · {self._status}"

    def details(self):
        return (
            f"Re-Examination request {self.request_id}\n"
            f"Student: {self.student_id}\n"
            f"Section: {self.section}\n"
            f"Reason: {self.reason}\n"
            f"Status: {self._status}"
        )


class MakeupRequest(Request):
    """Student asks for a makeup exam."""

    request_type = "makeup"
    label = "Makeup Exam"

    def validate(self):
        problem = self._validate_common()
        if problem:
            return problem
        if len(self.reason) < 10:
            return Result(False, "Please write a reason of at least 10 characters.")
        return Result(True, "OK")

    def summary(self):
        return f"Makeup Exam · student {self.student_id} · {self._status}"

    def details(self):
        return (
            f"Makeup Exam request {self.request_id}\n"
            f"Student: {self.student_id}\n"
            f"Section: {self.section}\n"
            f"Reason: {self.reason}\n"
            f"Status: {self._status}"
        )
# ---------------------------------------------------------------------------
# Registry: maps the saved type name to its class.
# Member C adds their types with ONE line each:
#     REQUEST_TYPES[ReExamRequest.request_type] = ReExamRequest
REQUEST_TYPES = {
    WithdrawalRequest.request_type: WithdrawalRequest,
    ComplaintRequest.request_type: ComplaintRequest,
    ReExamRequest.request_type: ReExamRequest,
    MakeupRequest.request_type: MakeupRequest,
}


def request_from_record(record):
    """Rebuild the correct request subclass from a saved record."""
    cls = REQUEST_TYPES.get(record.get("request_type"))
    if cls is None:
        raise ValueError(f"Unsupported request type: {record.get('request_type')!r}")
    return cls.from_record(record)
