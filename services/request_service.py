"""services/request_service.py  (Member D)

The service layer: it connects the bot (A) to the models and the database (B).
The bot NEVER touches the database. It only calls these methods.

Methods I assume Member B's Database has (agree on these with B!):
    db.save_request(request)                  -> saves, sets request.request_id if new
    db.get_request(request_id)                -> Request or None
    db.get_requests_by_student(student_id)    -> list of Request
    db.get_requests_for_sections(sections)    -> list of Request (open ones)
    db.get_admins_for_section(section)        -> list of Admin
    db.get_student(student_id)                -> Student or None
    db.save_student(student)
    db.cancel_registrations(student_id)

Attributes I assume: student.student_id, .telegram_id, .status, .section
                     admin.telegram_id, .sections (list)
"""
from models.request import Request, WithdrawalRequest, ComplaintRequest
from models.result import Result


class RequestService:
    # Maps the type name to a function that builds that request from the
    # student and the data the bot collected. C adds "reexam" and "makeup".
    BUILDERS = {
        "withdrawal": lambda s, d: WithdrawalRequest(
            s.student_id, s.section, d.get("reason")),
        "complaint": lambda s, d: ComplaintRequest(
            s.student_id, s.section, d.get("reason"), d.get("category")),
    }

    def __init__(self, db, notifier):
        self.db = db
        self.notifier = notifier

    # ---------- student side ----------
    def submit(self, student, request_type, data):
        builder = self.BUILDERS.get(request_type)
        if builder is None:
            return Result(False, "Unknown request type.")

        if student.status != "Active":
            return Result(False, "Only active students can send requests.")

        request = builder(student, data or {})

        checked = request.validate()          # polymorphism: each type checks itself
        if not checked.success:
            return checked

        if request_type == "withdrawal" and self._has_open(student, "withdrawal"):
            return Result(False, "You already have an open withdrawal request.")

        self.db.save_request(request)
        self._notify_admins(request)
        return Result(True, "Your request was sent and is now PENDING.")

    def requests_of(self, student):
        return self.db.get_requests_by_student(student.student_id)

    def submit_information(self, student, request_id, information):
        """Student answers an admin's question (status NEEDS_INFO -> PENDING)."""
        request = self.db.get_request(request_id)
        if request is None or request.student_id != str(student.student_id):
            return Result(False, "Request not found.")

        result = request.record_student_information(student.student_id, information)
        if not result.success:
            return result

        self.db.save_request(request)
        self._notify_admins(request)
        return Result(True, "Your answer was sent. The request is PENDING again.")

    # ---------- admin side ----------
    def pending_for(self, admin):
        """Open requests from the sections this admin handles."""
        return self.db.get_requests_for_sections(admin.sections)

    def review(self, admin, request_id, decision, note=""):
        request = self.db.get_request(request_id)
        if request is None:
            return Result(False, "Request not found.")
        if request.section not in admin.sections:
            return Result(False, "This request is not from your section.")
        if request.status == Request.NEEDS_INFO:
            return Result(False, "Waiting for the student to send the information.")
        if not request.is_open:
            return Result(False, f"This request is already {request.status}.")

        # Check the input BEFORE changing anything, so a failed review
        # never leaves the request half-changed.
        if decision not in ("approve", "reject", "ask_info"):
            return Result(False, "Unknown decision.")
        if decision in ("reject", "ask_info") and not (note or "").strip():
            if decision == "reject":
                return Result(False, "A reason is required to reject a request.")
            return Result(False, "Write what information you need from the student.")

        # opening a PENDING request automatically moves it to UNDER_REVIEW
        if request.status == Request.PENDING:
            started = request.start_review(admin.telegram_id)
            if not started.success:
                return started

        if decision == "approve":
            result = request.approve(admin.telegram_id, note)
        elif decision == "reject":
            result = request.reject(admin.telegram_id, note)
        else:
            result = request.request_information(admin.telegram_id, note)

        if not result.success:
            return result

        self.db.save_request(request)

        if request.status == Request.APPROVED and request.request_type == "withdrawal":
            self._apply_withdrawal(request)

        self._notify_student(request, note)
        return Result(True, f"Request is now {request.status}.")

    # ---------- private helpers ----------
    def _has_open(self, student, request_type):
        for r in self.db.get_requests_by_student(student.student_id):
            if r.request_type == request_type and r.is_open:
                return True
        return False

    def _apply_withdrawal(self, request):
        student = self.db.get_student(request.student_id)
        if student is not None:
            student.status = "Withdrawn"
            self.db.save_student(student)
            self.db.cancel_registrations(student.student_id)

    def _notify_admins(self, request):
        for admin in self.db.get_admins_for_section(request.section):
            self.notifier.send(
                admin.telegram_id,
                f"New request from section {request.section}:\n{request.summary()}")

    def _notify_student(self, request, note):
        student = self.db.get_student(request.student_id)
        if student is None:
            return
        text = f"Your {request.request_type} request is now {request.status}."
        if note:
            text += f"\nNote: {note}"
        self.notifier.send(student.telegram_id, text)
