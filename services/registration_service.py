
"""Member C registration business logic.

This service contains no Telegram framework or direct database calls.
Member B's Database should be injected at the integration boundary.
"""


"""Member C registration business logic."""

from models.course import MAX_YEAR
from models.registration import Registration
from models.request_course import (
    LocalCourseRequest,
    ReExamRequest,
    MakeupRequest,
)
from models.result import Result


MAX_CREDITS = 24
ACADEMIC_PERIOD = ""



class RegistrationService:
    CURRENT = "CURRENT"
    RETAKE = "RETAKE"

    def __init__(
        self,
        courses=None,
        registrations=None,
        grades=None,
        registration_open=True,
        credit_limit=MAX_CREDITS,
        academic_period=ACADEMIC_PERIOD,
    ):
        if courses is None:
            self.courses = []
        elif isinstance(courses, dict):
            self.courses = list(courses.values())
        else:
            self.courses = list(courses)

        self.registrations = list(registrations or [])
        self.grades = dict(grades or {})
        self.registration_open = registration_open
        self.credit_limit = int(credit_limit)
        self.academic_period = academic_period

        # Temporary in-memory stores for testing.
        self.applications = []
        self.mock_students = {}
        self.course_requests = []

    # --------------------------------------------------------
    # STUDENT VALIDATION
    # --------------------------------------------------------

    @staticmethod
    def _student_id(student):
        return getattr(student, "student_id", None)

    @staticmethod
    def _student_status(student):
        return str(
            getattr(student, "status", "") or ""
        ).strip().upper()

    def validate_student(self, student):
        if student is None:
            return Result(False, "Student record is required.")

        if not self._student_id(student):
            return Result(False, "Student ID is missing.")

        if self._student_status(student) not in ("ACTIVE", "REGISTERED"):
            return Result(False, "Student is not eligible for registration.")

        year = getattr(student, "year", None)
        if type(year) is not int or not 1 <= year <= MAX_YEAR:
            return Result(False, "Invalid student academic year.")

        semester = getattr(student, "semester", None)
        if type(semester) is not int or semester not in (1, 2):
            return Result(False, "Invalid student semester.")

        section = getattr(student, "section", None)
        if not isinstance(section, str) or not section.strip():
            return Result(False, "Student section is missing.")

        if not self.registration_open:
            return Result(False, "Registration period is closed.")

        return Result(True, "Student is eligible for registration.")

    # --------------------------------------------------------
    # ACADEMIC SYSTEM ADAPTER
    # --------------------------------------------------------

    @classmethod
    def from_academic_system(cls, academic_system, **kwargs):
        return cls(courses=academic_system.courses, **kwargs)

    # --------------------------------------------------------
    # MOCK STUDENT LOGIN FOR TESTING
    # --------------------------------------------------------

    @staticmethod
    def account_choices():
        return [
            "EXISTING_STUDENT_LOGIN",
            "NEW_STUDENT_APPLICATION",
        ]

    def add_mock_student(self, student):
        if student is None or not getattr(student, "student_id", None):
            return Result(False, "A valid student record is required.")

        sid = str(student.student_id).strip().upper()

        if not sid:
            return Result(False, "Student ID cannot be empty.")

        self.mock_students[sid] = student
        return Result(True, "Test student record added.", student)

    def existing_student_login(
        self,
        institutional_id,
        full_name,
        verification_code,
        expected_code="123456",
        telegram_id=None,
    ):
        sid = str(institutional_id or "").strip().upper()
        name = str(full_name or "").strip()
        code = str(verification_code or "").strip()

        if not sid:
            return Result(False, "Please enter your institutional Student ID.")

        if not name:
            return Result(False, "Please enter your full name.")

        if not code:
            return Result(False, "Please enter your verification code.")

        student = self.mock_students.get(sid)

        if student is None:
            return Result(
                False,
                "Student ID was not found in the test records. "
                "Please contact the registrar."
            )

        stored_name = str(
            getattr(student, "full_name", "") or ""
        ).strip()

        if name.casefold() != stored_name.casefold():
            return Result(False, "Full name does not match the student record.")

        if code != str(expected_code):
            return Result(False, "Verification code is incorrect.")

        if telegram_id is not None:
            existing_telegram_id = getattr(student, "telegram_id", None)

            if (
                existing_telegram_id is not None
                and str(existing_telegram_id) != str(telegram_id)
            ):
                return Result(
                    False,
                    "This student account is already linked "
                    "to another Telegram account."
                )

            student.telegram_id = telegram_id

        return Result(
            True,
            "Test login successful. Your Telegram account is linked.",
            student,
        )

    # --------------------------------------------------------
    # COURSE LOOKUP AND SELECTION
    # --------------------------------------------------------

    @staticmethod
    def parse_course_selection(selection):
        value = str(selection or "").strip().upper()

        if not value:
            return Result(False, "Enter a course code.")

        parts = value.split(":")

        if len(parts) > 2:
            return Result(False, "Use COURSECODE or COURSECODE:SECTION.")

        code = parts[0].strip()
        section = parts[1].strip() if len(parts) == 2 else None

        if not code:
            return Result(False, "Course code is missing.")

        if len(parts) == 2 and not section:
            return Result(False, "Section is missing after the colon.")

        return Result(True, "Course selection parsed.", (code, section))

    def find_course(self, course_code, section=None):
        code = str(course_code or "").strip().upper()

        matches = [
            course for course in self.courses
            if str(course.code).strip().upper() == code
        ]

        if section is not None:
            wanted_section = str(section).strip().upper()

            return next(
                (
                    course for course in matches
                    if str(course.section).strip().upper() == wanted_section
                ),
                None,
            )

        return matches[0] if len(matches) == 1 else None

    @staticmethod
    def _course_is_available(course):
        try:
            return course.can_register()
        except (AttributeError, TypeError):
            return False

    # --------------------------------------------------------
    # CURRENT SEMESTER AND RETAKE COURSES
    # --------------------------------------------------------

    def available_courses(self, student):
        return self.courses_for_current_semester(student)

    def courses_for_current_semester(self, student):
        if not self.validate_student(student).success:
            return []

        return [
            course for course in self.courses
            if course.year == student.year
            and course.semester == student.semester
            and course.section.upper() == str(student.section).upper()
            and self._course_is_available(course)
        ]

    def courses_for_retake(self, student):
        if not self.validate_student(student).success:
            return []

        approved_codes = {
            str(code).strip().upper()
            for code in getattr(student, "retake_course_codes", set())
        }

        current_period = (int(student.year), int(student.semester))
        candidates = []

        for course in self.courses:
            previous_period = (int(course.year), int(course.semester))

            if (
                course.code.upper() in approved_codes
                and previous_period < current_period
                and course.section.upper() == str(student.section).upper()
                and self._course_is_available(course)
            ):
                candidates.append(course)

        return candidates

    # --------------------------------------------------------
    # CREDIT TOTAL AND DUPLICATE CHECK
    # --------------------------------------------------------

    def _active_registrations(self, student):
        sid = str(self._student_id(student)).strip().upper()

        return [
            item for item in self.registrations
            if item.student_id == sid and item.is_active()
        ]

    def current_credit_total(self, student):
        total = 0

        for record in self._active_registrations(student):
            course = self.find_course(record.course_code, record.section)

            if course is not None:
                total += course.credits

        return total

    def _already_registered(self, student, course_code):
        code = str(course_code).strip().upper()

        return any(
            record.course_code == code
            for record in self._active_registrations(student)
        )

    # --------------------------------------------------------
    # REGISTER COURSE
    # --------------------------------------------------------

    def register(self, student, selection, registration_type="CURRENT"):
        eligible = self.validate_student(student)

        if not eligible.success:
            return eligible

        parsed = self.parse_course_selection(selection)

        if not parsed.success:
            return parsed

        code, typed_section = parsed.data
        section = typed_section or str(student.section).upper()
        course = self.find_course(code, section)

        if course is None:
            return Result(
                False,
                f"Offering {code}:{section} was not found. "
                "Use the exact course code and section."
            )

        kind = str(registration_type).strip().upper()

        if kind not in (self.CURRENT, self.RETAKE):
            return Result(
                False,
                "Registration type must be CURRENT or RETAKE."
            )

        if section != str(student.section).strip().upper():
            return Result(False, "Course belongs to another student section.")

        if kind == self.CURRENT:
            if (course.year, course.semester) != (
                student.year, student.semester
            ):
                return Result(
                    False,
                    "Course is outside your current year and semester."
                )
        else:
            allowed = {
                str(item).strip().upper()
                for item in getattr(student, "retake_course_codes", set())
            }

            if code not in allowed:
                return Result(False, "This course is not approved as your retake.")

            if (course.year, course.semester) >= (
                student.year, student.semester
            ):
                return Result(
                    False,
                    "A retake must belong to a previous semester."
                )

        if self._already_registered(student, code):
            return Result(False, "You are already registered for this course.")

        completed = getattr(student, "completed_course_codes", set())

        if (
            hasattr(course, "prerequisites_met")
            and not course.prerequisites_met(completed)
        ):
            return Result(
                False,
                "You have not completed the course prerequisites."
            )

        if not self._course_is_available(course):
            return Result(False, "Course is closed or full.")

        limit = min(
            int(getattr(student, "max_credit", self.credit_limit)),
            self.credit_limit,
        )

        old_total = self.current_credit_total(student)
        new_total = old_total + int(course.credits)

        if new_total > limit:
            return Result(
                False,
                f"Credit limit exceeded: {old_total} + {course.credits} "
                f"would be {new_total}; limit is {limit}."
            )

        try:
            record = Registration(
                student_id=student.student_id,
                course_code=course.code,
                section=course.section,
                year=course.year,
                semester=course.semester,
                academic_period=self.academic_period,
                registration_type=kind,
            )
        except (TypeError, ValueError) as error:
            return Result(False, str(error))

        try:
            course.enroll_one()
        except ValueError as error:
            return Result(False, str(error))

        self.registrations.append(record)

        return Result(
            True,
            f"Registered: {course.code}:{course.section} - {course.title}. "
            f"Total credits: {new_total}/{limit}.",
            record,
        )

    # --------------------------------------------------------
    # DROP COURSE
    # --------------------------------------------------------

    def drop(self, student, selection):
        eligible = self.validate_student(student)

        if not eligible.success:
            return eligible

        parsed = self.parse_course_selection(selection)

        if not parsed.success:
            return parsed

        code, typed_section = parsed.data
        section = typed_section or str(student.section).upper()
        sid = str(student.student_id).strip().upper()

        record = next(
            (
                item for item in self.registrations
                if item.student_id == sid
                and item.course_code == code
                and item.section == section
                and item.is_active()
            ),
            None,
        )

        if record is None:
            return Result(False, "No active registration found for that offering.")

        course = self.find_course(code, section)

        if course is None:
            return Result(False, "Course offering was not found.")

        try:
            course.release_one()
        except ValueError as error:
            return Result(False, str(error))

        record.drop()

        return Result(True, f"Dropped {code}:{section} successfully.")

    # --------------------------------------------------------
    # REGISTRATION HISTORY
    # --------------------------------------------------------

    def registration_history(self, student):
        sid = str(student.student_id).strip().upper()

        return [
            item for item in self.registrations
            if item.student_id == sid
        ]

    # --------------------------------------------------------
    # REGISTRATION CHECKLIST
    # --------------------------------------------------------

    def registration_checklist(self, student):
        if student is None:
            return [{
                "item": "Student profile",
                "status": "BLOCKED",
                "message": "Student record is required.",
            }]

        sid = str(self._student_id(student) or "").strip()
        name = str(getattr(student, "full_name", "") or "").strip()
        year = getattr(student, "year", None)
        semester = getattr(student, "semester", None)
        section = str(getattr(student, "section", "") or "").strip()

        records = self._active_registrations(student)
        credits = self.current_credit_total(student)

        limit = min(
            int(getattr(student, "max_credit", self.credit_limit)),
            self.credit_limit,
        )

        offerings = [
            course for course in self.courses
            if course.year == year
            and course.semester == semester
            and course.section.upper() == section.upper()
        ]

        status = self._student_status(student)

        return [
            {
                "item": "Student identity",
                "status": "COMPLETE" if sid and name else "BLOCKED",
                "message": (
                    "Student ID and name are available."
                    if sid and name else "Student ID or name is missing."
                ),
            },
            {
                "item": "Academic status",
                "status": (
                    "COMPLETE"
                    if status in ("ACTIVE", "REGISTERED") else "BLOCKED"
                ),
                "message": f"Current status: {status}.",
            },
            {
                "item": "Academic placement",
                "status": (
                    "COMPLETE"
                    if isinstance(year, int)
                    and 1 <= year <= MAX_YEAR
                    and semester in (1, 2)
                    and section else "BLOCKED"
                ),
                "message": (
                    f"Year: {year} | Semester: {semester} | "
                    f"Section: {section or 'Not assigned'}."
                ),
            },
            {
                "item": "Registration period",
                "status": "COMPLETE" if self.registration_open else "BLOCKED",
                "message": (
                    "Registration is open."
                    if self.registration_open else "Registration period is closed."
                ),
            },
            {
                "item": "Current curriculum offerings",
                "status": "COMPLETE" if offerings else "ACTION REQUIRED",
                "message": (
                    f"{len(offerings)} course offering(s) found "
                    "for your placement."
                    if offerings else
                    "No course offerings match your current placement."
                ),
            },
            {
                "item": "Course selection",
                "status": "COMPLETE" if records else "ACTION REQUIRED",
                "message": (
                    f"{len(records)} course(s) currently registered."
                    if records else
                    "No courses registered yet. Select eligible courses."
                ),
            },
            {
                "item": "Credit limit",
                "status": "COMPLETE" if credits <= limit else "BLOCKED",
                "message": f"Current credits: {credits}/{limit}.",
            },
        ]

    def registration_checklist_report(self, student):
        checks = self.registration_checklist(student)

        lines = [
            "================ REGISTRATION CHECKLIST ================"
        ]

        for number, check in enumerate(checks, 1):
            lines.append(
                f"{number}. [{check['status']}] "
                f"{check['item']}: {check['message']}"
            )

        complete = sum(
            item["status"] == "COMPLETE" for item in checks
        )

        lines.append(f"Checklist completed: {complete}/{len(checks)}")
        lines.append(
            "Note: this is a demo checklist; official document/finance "
            "requirements must come from the registrar."
        )

        return "\n".join(lines)

    # --------------------------------------------------------
    # RE-EXAM AND MAKEUP REQUESTS
    # --------------------------------------------------------

    def _submit_course_request(
        self,
        request_class,
        student,
        selection,
        reason,
        assessment_name="",
    ):
        if student is None or not self._student_id(student):
            return Result(False, "A verified student record is required.")

        if self._student_status(student) not in ("ACTIVE", "REGISTERED"):
            return Result(False, "Student status does not allow course requests.")

        parsed = self.parse_course_selection(selection)

        if not parsed.success:
            return parsed

        code, typed_section = parsed.data
        section = typed_section or str(student.section).strip().upper()
        course = self.find_course(code, section)

        if course is None:
            return Result(
                False,
                f"Course offering {code}:{section} was not found."
            )

        if section != str(student.section).strip().upper():
            return Result(False, "Course belongs to another student section.")

        history = self.registration_history(student)

        was_registered = any(
            item.course_code == code and item.section == section
            for item in history
        )

        if not was_registered:
            return Result(
                False,
                "You must have a registration record for this course "
                "before requesting an exam."
            )

        try:
            request = request_class(
                student_id=student.student_id,
                course_code=code,
                reason=reason,
                assessment_name=assessment_name,
            )
        except (TypeError, ValueError) as error:
            return Result(False, str(error))

        self.course_requests.append(request)

        return Result(
            True,
            f"{request.REQUEST_TYPE.replace('_', ' ').title()} "
            f"request submitted. Status: PENDING APPROVAL. "
            f"Request ID: {request.request_id}",
            request,
        )

    def submit_reexam_request(
        self, student, selection, reason, assessment_name=""
    ):
        return self._submit_course_request(
            ReExamRequest, student, selection, reason, assessment_name
        )

    def submit_makeup_request(
        self, student, selection, reason, assessment_name=""
    ):
        return self._submit_course_request(
            MakeupRequest, student, selection, reason, assessment_name
        )

    def course_requests_for_student(self, student):
        sid = str(self._student_id(student) or "").strip().upper()

        return [
            request for request in self.course_requests
            if request.student_id == sid
        ]

    def pending_course_requests(self):
        return [
            request for request in self.course_requests
            if request.status == LocalCourseRequest.PENDING
        ]

    def review_course_request(self, request_id, admin_id, decision, note=""):
        request = next(
            (
                item for item in self.course_requests
                if item.request_id == request_id
            ),
            None,
        )

        if request is None:
            return Result(False, "Course request was not found.")

        decision = str(decision or "").strip().upper()

        if decision in ("A", "APPROVE", "APPROVED"):
            return request.approve(admin_id, note)

        if decision in ("R", "REJECT", "REJECTED"):
            return request.reject(admin_id, note)

        return Result(
            False,
            "Decision must be A/APPROVE or R/REJECT."
        )

    # --------------------------------------------------------
    # REGISTRATION SLIP
    # --------------------------------------------------------

    def registration_slip(self, student):
        records = self._active_registrations(student)

        if not records:
            return "No active course registrations."

        lines = [
            "=============== REGISTRATION SLIP ===============",
            f"Student: {student.full_name}",
            f"Student ID: {student.student_id}",
            f"Department: {getattr(student, 'department', 'N/A')}",
            f"Year: {student.year} | Semester: {student.semester}",
            f"Section: {student.section}",
            f"Academic period: {self.academic_period}",
            "--------------------------------------------------",
        ]

        total = 0

        for number, record in enumerate(records, 1):
            course = self.find_course(record.course_code, record.section)

            if course is None:
                continue

            total += course.credits

            lines.append(
                f"{number}. {course.code}:{course.section} - "
                f"{course.title} | {course.credits} CH | {course.schedule}"
            )

        student_limit = min(
            int(getattr(student, "max_credit", self.credit_limit)),
            self.credit_limit,
        )

        lines.extend([
            "--------------------------------------------------",
            f"Total registered credit hours: {total}/{student_limit}",
            "==================================================",
        ])

        return "\n".join(lines)

    # --------------------------------------------------------
    # SCHEDULE
    # --------------------------------------------------------

    def schedule(self, student):
        records = self._active_registrations(student)

        if not records:
            return "No registered course schedule."

        lines = ["================ MY SCHEDULE ================"]

        for record in records:
            course = self.find_course(record.course_code, record.section)

            if course:
                lines.append(
                    f"{course.schedule}: {course.code}:{course.section} "
                    f"- {course.title} | {course.instructor}"
                )

        return "\n".join(lines)

    # --------------------------------------------------------
    # GRADES
    # --------------------------------------------------------

    def add_test_grade(self, student_id, course_code, grade):
        """TEST ONLY. Official grades must come from shared records."""
        sid = str(student_id).strip().upper()
        code = str(course_code).strip().upper()

        self.grades.setdefault(sid, {})[code] = grade

        return Result(True, "Test grade saved.")

    def grade_report(self, student):
        grades = self.grades.get(
            str(student.student_id).strip().upper(), {}
        )

        if not grades:
            return (
                "No grades available yet. "
                "Official grade integration is pending."
            )

        lines = ["================ GRADE REPORT ================"]

        for code, grade in grades.items():
            offerings = [
                course for course in self.courses
                if course.code.upper() == code
            ]

            title = offerings[0].title if offerings else "Unknown course"
            lines.append(f"{code} - {title}: {grade}")

        return "\n".join(lines)
