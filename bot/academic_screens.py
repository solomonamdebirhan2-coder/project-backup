"""Framework-independent Telegram screen builders for Member C.

These methods return text and inline-keyboard dictionaries. They are not
Telegram handlers; connect them to the team's aiogram/bot layer.
"""


class TelegramAcademicScreens:
    
    @staticmethod
    def _screen(text, buttons=None):
        return {
            "text": text,
            "inline_keyboard": [
                [{"text": label, "callback_data": callback}]
                for label, callback in (buttons or [])
            ],
        }

    
    @classmethod
    def student_menu(cls, student):
        text = (
            f"Academic Services\nStudent: {student.full_name}\n"
            f"ID: {student.student_id}\nYear {student.year} | "
            f"Semester {student.semester} | Section {student.section}"
        )
        buttons = [
            ("Registration", "academic:registration"),
            ("Add / Drop", "academic:add_drop"),
            ("Registration Slip", "academic:slip"),
            ("Schedule", "academic:schedule"),
            ("Grades", "academic:grades"),
            ("Checklist", "academic:checklist"),
            ("Re-Exam", "academic:reexam"),
            ("Makeup", "academic:makeup"),
        ]
        return cls._screen(text, buttons)

    
    @classmethod
    def registration(cls, student, service):
        courses = service.courses_for_current_semester(student)
        if not courses:
            return cls._screen("No eligible current-semester courses are available.")
        lines = ["Course Registration"]
        buttons = []
        for course in courses:
            lines.append(f"{course.code} - {course.title} | {course.credits} CH | {course.schedule}")
            buttons.append((f"Register {course.code}", f"academic:register:{course.code}:{course.section}"))
        return cls._screen("\n".join(lines), buttons)

  
    @classmethod
    def add_drop(cls, student, service):
        active = service._active_registrations(student)
        available = service.courses_for_current_semester(student)
        lines = ["Add / Drop Courses", f"Active registrations: {len(active)}"]
        buttons = []
        for course in available:
            if not service._already_registered(student, course.code):
                buttons.append((f"Add {course.code}", f"academic:add:{course.code}:{course.section}"))
        for record in active:
            buttons.append((f"Drop {record.course_code}", f"academic:drop:{record.course_code}:{record.section}"))
        if not buttons:
            lines.append("No add/drop actions are currently available.")
        return cls._screen("\n".join(lines), buttons)

    @classmethod
    def slip(cls, student, service):
        return cls._screen(service.registration_slip(student))

   
    @classmethod
    def schedule(cls, student, service):
        return cls._screen(service.schedule(student))

  
    @classmethod
    def grades(cls, student, service):
        return cls._screen(service.grade_report(student))

   
    @classmethod
    def checklist(cls, student, service):
        return cls._screen(service.registration_checklist_report(student))

    
    @classmethod
    def course_request(cls, student, service, request_type):
        request_type = str(request_type).strip().lower()
        if request_type not in ("reexam", "makeup"):
            return cls._screen("Unknown course request type.")
        history = service.registration_history(student)
        offerings = sorted({(r.course_code, r.section) for r in history})
        title = "Re-Exam Request" if request_type == "reexam" else "Makeup Request"
        if not offerings:
            return cls._screen(f"{title}\nRegister or have a registration history for a course first.")
        buttons = [
            (f"{code} - Section {section}", f"academic:{request_type}:{code}:{section}")
            for code, section in offerings
        ]
        return cls._screen(f"{title}\nChoose a previously registered course:", buttons)
