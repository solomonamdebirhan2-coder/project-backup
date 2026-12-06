class User:
    def __init__(self, full_name, telegram_id=None):
        self.full_name = full_name
        self.telegram_id = telegram_id


class Student(User):
    def __init__(
        self,
        full_name,
        student_id,
        department,
        year,
        semester,
        section,
        status="ACTIVE",
        telegram_id=None,
        email=None
    ):
        super().__init__(full_name, telegram_id)
        self.student_id = student_id
        self.department = department
        self.year = year
        self.semester = semester
        self.section = section
        self.status = status
        self.email = email


class Admin(User):
    def __init__(self, admin_id, full_name, sections, telegram_id=None):
        super().__init__(full_name, telegram_id)
        self.admin_id = admin_id
        self.sections = sections
