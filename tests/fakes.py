"""Small test doubles; these are not production project models."""


class FakeResult:
    def __init__(self, success, message):
        self.success = success
        self.message = message


class FakeStudent:
    def __init__(self, student_id="STU001", section="A", telegram_id=1001, status="Active"):
        self.student_id = student_id
        self.section = section
        self.telegram_id = telegram_id
        self.status = status


class FakeAdmin:
    def __init__(self, telegram_id=2001, section="A", sections=None):
        self.telegram_id = telegram_id
        if sections is not None:
            self.sections = sections
        elif isinstance(section, list):
            self.sections = section
        else:
            self.sections = [section]
        self.section = self.sections[0] if self.sections else "A"


class FakeNotifier:
    def __init__(self):
        self.messages = []

    def send(self, telegram_id, text):
        self.messages.append((telegram_id, text))


class FakeRegistrationService:
    def __init__(self, result=None):
        self.result = result or FakeResult(True, "Course dropped.")
        self.calls = []

    def drop(self, student, course_code):
        self.calls.append((student.student_id, course_code))
        return self.result


class FakeDatabase:
    def __init__(self, students=None, admins=None):
        self.students = {
            student.student_id: student for student in (students or [])
        }
        self.admins = {
            admin.telegram_id: admin for admin in (admins or [])
        }
        self.requests = {}
        self.request_history = {}
        self.persisted_events = []
        self.registrations_cancelled = False

    def get_student(self, student_id):
        return self.students.get(student_id)

    def save_student(self, student):
        self.students[student.student_id] = student

    def get_admin(self, telegram_id):
        return self.admins.get(telegram_id)

    def get_admins_by_section(self, section):
        return [
            admin for admin in self.admins.values()
            if admin.section == section or section in admin.sections
        ]

    def get_admins_for_section(self, section):
        return self.get_admins_by_section(section)

    def save_request(self, request):
        if not getattr(request, "request_id", None):
            request.request_id = len(self.requests) + 1
        self.requests[request.request_id] = request
        return request.request_id

    def update_request(self, request):
        self.requests[request.request_id] = request

    def get_request(self, request_id):
        return self.requests.get(request_id)

    def get_requests_by_student(self, student_id):
        return [
            request for request in self.requests.values()
            if request.student_id == student_id
        ]

    def get_requests_for_section(self, section, statuses=None):
        if statuses is None:
            return [r for r in self.requests.values() if r.section == section]
        return [
            request for request in self.requests.values()
            if request.section == section and request.status in statuses
        ]

    def get_requests_for_sections(self, sections):
        if isinstance(sections, str):
            sections = [sections]
        return [
            request for request in self.requests.values()
            if request.section in sections
        ]

    def save_request_history(self, request_id, events):
        self.request_history[request_id] = [dict(event) for event in events]
        self.persisted_events.append((request_id, len(events)))

    def cancel_registrations(self, student_id):
        self.registrations_cancelled = True