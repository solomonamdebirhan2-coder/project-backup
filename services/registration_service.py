"""Member C registration business logic.

This service contains no Telegram framework or direct database calls. Member B's
Database should be injected/referenced at the integration boundary.
"""

from config import ACADEMIC_PERIOD, MAX_CREDITS, MAX_YEAR
from models.demo_support import MockStudent, StudentApplication
from models.registration import Registration
from models.request_course import LocalCourseRequest, ReExamRequest, MakeupRequest
from models.result import Result


class RegistrationService:
    CURRENT = "CURRENT"
    RETAKE = "RETAKE"

    def __init__(
        self,
        courses=None,
        registrations=None,
        grades=None,
        registration_open=True,  # [EDIT HERE] True/False for local testing only
        credit_limit=MAX_CREDITS,  # [EDIT HERE] normally use official credit limit
        academic_period=ACADEMIC_PERIOD  # [EDIT HERE] set the correct academic year
    ):
        # Accept either a list of Course objects or the course dictionary
        # used by the supplied AcademicSystem (key -> Course).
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

        # Temporary in-memory stores for standalone testing.
        self.applications = []
        self.mock_students = {}
        self.course_requests = []  # Local-only request queue; connect Member D/Database later.

    @classmethod
    def from_academic_system(cls, academic_system, **kwargs):
        """
        Optional adapter for the AcademicSystem in course.py.
        It reuses the exact Course objects held by that system.
        """
        return cls(
            courses=academic_system.courses,
            **kwargs
        )

    # --------------------------------------------------------
    # ACCOUNT CHOICES / MOCK LOGIN
    # --------------------------------------------------------

   
    @staticmethod
    def account_choices():
        return ["EXISTING_STUDENT_LOGIN", "NEW_STUDENT_APPLICATION"]

    def add_mock_student(self, student):
        """TEST ONLY: acts like a student record returned by Database."""
        self.mock_students[str(student.student_id).strip().upper()] = student

    def existing_student_login(
        self,
        institutional_id,
        full_name,
        verification_code,
        expected_code="123456",
        telegram_id=None
    ):
        """
        TEST ONLY.
        Later replace this method's mock lookup/code check with:
            student = Database.get_student(institutional_id)
            AuthService.link_account(telegram_id, institutional_id, code)
        """
        sid = str(institutional_id).strip().upper()
        student = self.mock_students.get(sid)

        if student is None:
            return Result(False, "Student ID was not found in the test records.")
        if student.full_name.strip().casefold() != str(full_name).strip().casefold():
            return Result(False, "Full name does not match the student record.")
        if str(verification_code) != str(expected_code):
            return Result(False, "Verification code is incorrect.")

        if telegram_id is not None:
            student.telegram_id = telegram_id

        return Result(
            True,
            "Test verification successful. Connect AuthService.link_account() later.",
            student
        )

    #ssssssssssssssssssssssssssssssssssssssssssssssssss
    # NEW STUDENT APPLICATION mothode
    # mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm

    def submit_new_student_application(
        self, full_name, phone, department, requested_year, documents=None
    ):
        try:
            application = StudentApplication(
                full_name, phone, department, requested_year, documents
            )
        except (TypeError, ValueError) as error:
            return Result(False, str(error))

        self.applications.append(application)
        return Result(
            True,
            "Application submitted to the test admin queue. Wait for approval.",
            application
        )

    def review_new_student_application(
        self, application_id, admin_id, decision,
        issued_student_id=None, note=""
    ):
        application = next(
            (item for item in self.applications
             if item.application_id == application_id),
            None
        )
        if application is None:
            return Result(False, "Application not found.")

        decision = str(decision).strip().upper()
        if decision in ("APPROVE", "APPROVED"):
            return application.approve(admin_id, issued_student_id, note)
        if decision in ("REJECT", "REJECTED"):
            return application.reject(admin_id, note)
        return Result(False, "Decision must be APPROVE or REJECT.")

    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    @staticmethod
    def _student_id(student):
        return getattr(student, "student_id", None)

    @staticmethod
    def _student_status(student):
        value = getattr(student, "status", "ACTIVE")
        if callable(value):
            value = value()
        return str(value).strip().upper()

    def validate_student(self, student):
        if student is None:
            return Result(False, "Student record is required.")
        if not self._student_id(student):
            return Result(False, "Institutional student ID is missing.")
        if self._student_status(student) not in ("ACTIVE", "REGISTERED"):
            return Result(False, "Student status does not allow registration.")
        if not self.registration_open:
            return Result(False, "Registration period is closed.")
        return Result(True, "Student is eligible to register.")

    # --------------------------------------------------------
    # COURSE CODE AND SECTION LOOKUP
    # Compatible with Course.key, e.g. AI2020:A and AI2020:B.
    # --------------------------------------------------------

  
    @staticmethod
    def parse_course_selection(selection):
        value = str(selection).strip().upper()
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
        """
        If section is supplied, return that exact offering.
        If section is omitted, return the matching student's section
        only when the caller supplies it, otherwise return a course
        only if the code has exactly one offering.
        """
        code = str(course_code).strip().upper()
        matches = [
            course for course in self.courses
            if str(course.code).strip().upper() == code
        ]

        if section is not None:
            wanted_section = str(section).strip().upper()
            return next(
                (c for c in matches if c.section.upper() == wanted_section),
                None
            )

        return matches[0] if len(matches) == 1 else None

  
  
    @staticmethod
    def _course_is_available(course):
        try:
            return course.can_register()
        except (AttributeError, TypeError):
            return False

    # --------------------------------------------------------
    # CURRENT SEMESTER AND RETAKE COURSE LISTS
    # --------------------------------------------------------

    def available_courses(self, student):
        """Shared team-contract name: return eligible courses for this student."""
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

        approved_retake_codes = {
            str(code).strip().upper()
            for code in getattr(student, "retake_course_codes", set())
        }

        current_period = (int(student.year), int(student.semester))
        candidates = []

        for course in self.courses:
            previous_period = (int(course.year), int(course.semester))
            if (
                course.code.upper() in approved_retake_codes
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
    # REGISTER mothode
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
            return Result(False, "Registration type must be CURRENT or RETAKE.")

        if section != str(student.section).strip().upper():
            return Result(False, "Course belongs to another student section.")

        if kind == self.CURRENT:
            if (course.year, course.semester) != (student.year, student.semester):
                return Result(
                    False,
                    "Course is outside your current year and semester."
                )
        else:
            allowed = {
                str(x).strip().upper()
                for x in getattr(student, "retake_course_codes", set())
            }
            if code not in allowed:
                return Result(False, "This course is not approved as your retake.")
            if (course.year, course.semester) >= (student.year, student.semester):
                return Result(False, "A retake must belong to a previous semester.")

        if self._already_registered(student, code):
            return Result(False, "You are already registered for this course.")

        completed = getattr(student, "completed_course_codes", set())
        if hasattr(course, "prerequisites_met") and not course.prerequisites_met(completed):
            return Result(False, "You have not completed the course prerequisites.")

        if not self._course_is_available(course):
            return Result(False, "Course is closed or full.")

        limit = min(
            int(getattr(student, "max_credit", self.credit_limit)),
            self.credit_limit
        )
        old_total = self.current_credit_total(student)
        new_total = old_total + int(course.credits)

        if new_total > limit:
            return Result(
                False,
                f"Credit limit exceeded: {old_total} + {course.credits} "
                f"would be {new_total}; limit is {limit}."
            )

        # IMPORTANT: The supplied Course.enroll_one() returns None on success.
        # It raises ValueError on failure. Do NOT test its return value.
        try:
            course.enroll_one()
        except ValueError as error:
            return Result(False, str(error))

        record = Registration(
            student_id=student.student_id,
            course_code=course.code,
            section=course.section,
            year=course.year,
            semester=course.semester,
            academic_period=self.academic_period,
            registration_type=kind
        )
        self.registrations.append(record)

        return Result(
            True,
            f"Registered: {course.code}:{course.section} - {course.title}. "
            f"Total credits: {new_total}/{limit}.",
            record
        )

    # --------------------------------------------------------
    # DROP method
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
            None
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
        """Return a practical checklist without inventing official requirements."""
        if student is None:
            return [{"item": "Student profile", "status": "BLOCKED",
                     "message": "Student record is required."}]

        sid = str(self._student_id(student) or "").strip()
        name = str(getattr(student, "full_name", "") or "").strip()
        year = getattr(student, "year", None)
        semester = getattr(student, "semester", None)
        section = str(getattr(student, "section", "") or "").strip()
        records = self._active_registrations(student)
        credits = self.current_credit_total(student)
        limit = min(int(getattr(student, "max_credit", self.credit_limit)), self.credit_limit)
        offerings = [
            c for c in self.courses
            if c.year == year and c.semester == semester
            and c.section.upper() == section.upper()
        ]

        checks = [
            {"item": "Student identity", "status": "COMPLETE" if sid and name else "BLOCKED",
             "message": "Student ID and name are available." if sid and name else "Student ID or name is missing."},
            {"item": "Academic status", "status": "COMPLETE" if self._student_status(student) in ("ACTIVE", "REGISTERED") else "BLOCKED",
             "message": f"Current status: {self._student_status(student)}."},
            {"item": "Academic placement", "status": "COMPLETE" if isinstance(year, int) and 1 <= year <= MAX_YEAR and semester in (1, 2) and section else "BLOCKED",
             "message": f"Year: {year} | Semester: {semester} | Section: {section or 'Not assigned'}."},
            {"item": "Registration period", "status": "COMPLETE" if self.registration_open else "BLOCKED",
             "message": "Registration is open." if self.registration_open else "Registration period is closed."},
            {"item": "Current curriculum offerings", "status": "COMPLETE" if offerings else "ACTION REQUIRED",
             "message": f"{len(offerings)} course offering(s) found for your placement." if offerings else "No course offerings match your current placement."},
            {"item": "Course selection", "status": "COMPLETE" if records else "ACTION REQUIRED",
             "message": f"{len(records)} course(s) currently registered." if records else "No courses registered yet. Select eligible courses."},
            {"item": "Credit limit", "status": "COMPLETE" if credits <= limit else "BLOCKED",
             "message": f"Current credits: {credits}/{limit}."},
        ]
        return checks

    def registration_checklist_report(self, student):
        checks = self.registration_checklist(student)
        lines = ["================ REGISTRATION CHECKLIST ================"]
        for number, check in enumerate(checks, 1):
            lines.append(f"{number}. [{check['status']}] {check['item']}: {check['message']}")
        complete = sum(item["status"] == "COMPLETE" for item in checks)
        lines.append(f"Checklist completed: {complete}/{len(checks)}")
        lines.append("Note: this is a demo checklist; official document/finance requirements must come from the registrar.")
        return "\n".join(lines)

    # --------------------------------------------------------
    # RE-EXAM AND MAKEUP REQUESTS
    # --------------------------------------------------------

    def _submit_course_request(self, request_class, student, selection, reason, assessment_name=""):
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
            return Result(False, f"Course offering {code}:{section} was not found.")
        if section != str(student.section).strip().upper():
            return Result(False, "Course belongs to another student section.")

        history = self.registration_history(student)
        was_registered = any(
            item.course_code == code and item.section == section
            for item in history
        )
        if not was_registered:
            return Result(False, "You must have a registration record for this course before requesting an exam.")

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
            f"{request.REQUEST_TYPE.replace('_', ' ').title()} request submitted. Status: PENDING APPROVAL. Request ID: {request.request_id}",
            request,
        )

    def submit_reexam_request(self, student, selection, reason, assessment_name=""):
        return self._submit_course_request(ReExamRequest, student, selection, reason, assessment_name)

    def submit_makeup_request(self, student, selection, reason, assessment_name=""):
        return self._submit_course_request(MakeupRequest, student, selection, reason, assessment_name)

    def course_requests_for_student(self, student):
        sid = str(self._student_id(student) or "").strip().upper()
        return [request for request in self.course_requests if request.student_id == sid]

    def pending_course_requests(self):
        return [request for request in self.course_requests if request.status == LocalCourseRequest.PENDING]

    def review_course_request(self, request_id, admin_id, decision, note=""):
        request = next((item for item in self.course_requests if item.request_id == request_id), None)
        if request is None:
            return Result(False, "Course request was not found.")
        decision = str(decision or "").strip().upper()
        if decision in ("A", "APPROVE", "APPROVED"):
            return request.approve(admin_id, note)
        if decision in ("R", "REJECT", "REJECTED"):
            return request.reject(admin_id, note)
        return Result(False, "Decision must be A/APPROVE or R/REJECT.")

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
                f"{number}. {course.code}:{course.section} - {course.title} "
                f"| {course.credits} CH | {course.schedule}"
            )

        lines.extend([
            "--------------------------------------------------",
            f"Total registered credit hours: {total}/{self.credit_limit}",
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
    # GRADES PLACEHOLDER
    # --------------------------------------------------------

    def add_test_grade(self, student_id, course_code, grade):
        """TEST ONLY. Official grades must come from the shared records."""
        sid = str(student_id).strip().upper()
        code = str(course_code).strip().upper()
        self.grades.setdefault(sid, {})[code] = grade
        return Result(True, "Test grade saved.")

    def grade_report(self, student):
        grades = self.grades.get(str(student.student_id).strip().upper(), {})
        if not grades:
            return "No grades available yet. Official grade integration is pending."

        lines = ["================ GRADE REPORT ================"]
        for code, grade in grades.items():
            offerings = [c for c in self.courses if c.code.upper() == code]
            title = offerings[0].title if offerings else "Unknown course"
            lines.append(f"{code} - {title}: {grade}")
        return "\n".join(lines)
