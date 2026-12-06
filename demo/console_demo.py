"""Interactive console demo for Member C's academic registration module.

Run from the project root with: python run_demo.py
All student, grade, and application data here are mock-only and held in memory.
"""

from data.sample_courses import build_sample_courses
from models.demo_support import MockStudent
from services.course_catalog import courses_table
from services.registration_service import RegistrationService


def ask_number(prompt, allowed):
    allowed = tuple(allowed)
    while True:
        answer = input(prompt).strip()
        if answer.isdigit() and int(answer) in allowed:
            return int(answer)
        print('Choose one of:', ', '.join(map(str, allowed)))


def run_demo():
    """Run the complete interactive Member C course/registration menu."""
    courses = build_sample_courses()  # Keep this file's own Course objects.
    service = RegistrationService(courses=courses, academic_period="2026/2027")

    # [EDIT HERE - TEST STUDENT] Replace with fake test data matching ROWS.
    student1 = MockStudent(
        student_id="ttbr/0226/18",
        full_name="solomon amdebirhan",
        year=2,
        semester=1,
        section="A",
        department="AI Technology",
        retake_course_codes={"AI1060"},
        completed_course_codes={"AI1010"}
    )
    student2=MockStudent(
        student_id="ttbr/0224/18",
        full_name="sisy mola",
        year=2,
        semester=1,
        section="A",
        department="cyber security ",
        retake_course_codes={"AI1060"},
        completed_course_codes={"AI1010"}
    )
    student3=MockStudent(
        student_id="ttbr/0227/18",
        full_name="solomon mesfin",
        year=2,
        semester=1,
        section="A",
        department="AI Technology",
        retake_course_codes={"AI1060"},
        completed_course_codes={"AI1010"}
    )
    student4=MockStudent(
        student_id="ttbr/0010",
        full_name="asres muntaye",
        year=2,
        semester=1,
        section="A",
        department="AI technology",
        retake_course_codes={"AI1060"},
        completed_course_codes={"AI1010"}
    )
        
    service.add_mock_student(student1)
    service.add_mock_student(student2)
    service.add_mock_student(student3)
    service.add_mock_student(student4)

    # [DEMO ONLY] Example grade data; replace with Member B/official grade data.
    service.add_test_grade(student1.student_id, "AI2020", "A")
    service.add_test_grade(student2.student_id, "AI2020", "B+")

    pending_readmissions = []  # Local-only queue; connect shared Database later.
    active_student = None

    def show_courses(student, retake=False):
        items = (service.courses_for_retake(student) if retake
                 else service.courses_for_current_semester(student))
        if not items:
            print("No eligible courses found for your academic record.")
            return
        print("\nCOURSES - Year", student.year, "Semester", student.semester,
              "Section", student.section)
        for i, course in enumerate(items, 1):
            print(f"{i}. {course.code} | {course.title} | {course.credits} CH "
                  f"| Section {course.section} | {course.schedule} "
                  f"| Exam: {course.exam_date} | {course.status}")

    def choose_from(items, prompt="Choose course number: "):
        if not items:
            print("No courses available.")
            return None
        for i, course in enumerate(items, 1):
            print(f"{i}. {course.code} - {course.title} "
                  f"({course.credits} CH, Section {course.section})")
        print("0. Cancel")
        choice = ask_number(prompt, range(len(items) + 1))
        return items[choice - 1] if choice else None

    def student_menu(student):
        while True:
            print("\n========== STUDENT REGISTRAR MENU ==========")
            print(f"Student: {student.full_name} | ID: {student.student_id}")
            print(f"Department: {student.department} | Year: {student.year} "
                  f"| Semester: {student.semester} | Section: {student.section}")
            options = [
                "View registration status",
                "Register / choose current-semester courses",
                "Add another course",
                "Drop a registered course",
                "View exam schedule",
                "Submit readmission request",
                "View registration slip",
                "View class schedule",
                "View registration history",
                "View available retake courses",
                "Browse courses by year / semester / section",
                "View grades",
                "View registration checklist",
                "Submit Re-Exam request",
                "Submit Makeup request",
                "Logout"
            ]
            for number, label in enumerate(options, 1):
                print(f"{number}. {label}")
            print("0. Exit program")
            choice = ask_number("Select an option: ", range(len(options) + 1))
            if choice == 0:
                return False
            if choice == 16:
                return True
            if choice == 1:
                records = service.registration_history(student)
                active = [r for r in records if r.is_active()]
                print("Status: REGISTERED" if active else "Status: NOT YET REGISTERED")
                print(f"Active courses: {len(active)} | Credits: "
                      f"{service.current_credit_total(student)}")
            elif choice in (2, 3):
                available = service.courses_for_current_semester(student)
                if not available:
                    print("No current-semester courses available.")
                    continue
                print("\nChoose your course section from your verified student profile.")
                course = choose_from(available)
                if course:
                    result = service.register(student, course.key)
                    print(result.message)
            elif choice == 4:
                active = [r for r in service.registration_history(student) if r.is_active()]
                choices = [service.find_course(r.course_code, r.section) for r in active]
                course = choose_from([c for c in choices if c])
                if course:
                    print(service.drop(student, course.key).message)
            elif choice == 5:
                active = [r for r in service.registration_history(student) if r.is_active()]
                if not active:
                    print("Register courses first to view their exam schedule.")
                else:
                    print("\n========== EXAM SCHEDULE ==========")
                    for record in active:
                        course = service.find_course(record.course_code, record.section)
                        if course:
                            print(f"{course.code} - {course.title}: {course.exam_date}")
            elif choice == 6:
                print("READMISSION REQUEST")
                reason = input("Reason for readmission: ").strip()
                if not reason:
                    print("Reason is required; request not submitted.")
                else:
                    request = {"student_id": student.student_id,
                               "name": student.full_name,
                               "reason": reason, "status": "PENDING"}
                    pending_readmissions.append(request)
                    print("Readmission request submitted. Status: PENDING APPROVAL.")
                    print("Wait for registrar/admin review. This demo does not approve it automatically.")
            elif choice == 7:
                print(service.registration_slip(student))
            elif choice == 8:
                print(service.schedule(student))
            elif choice == 9:
                history = service.registration_history(student)
                if not history:
                    print("No registration history.")
                else:
                    for record in history:
                        print(f"{record.course_code}:{record.section} | "
                              f"{record.year}/{record.semester} | {record.status} | "
                              f"{record.registration_type}")
            elif choice == 10:
                show_courses(student, retake=True)
            elif choice == 11:
                # Browsing is allowed, but registration is still restricted
                # to the year/semester/section in the verified student record.
                year = ask_number("Browse year (1-4): ", (1, 2, 3, 4))
                semester = ask_number("Choose semester (1 or 2): ", (1, 2))
                matching = [c for c in courses
                            if c.year == year and c.semester == semester]
                sections = sorted({c.section for c in matching})
                if not sections:
                    print("No courses for that year and semester.")
                else:
                    print("Available sections:", ", ".join(sections))
                    section = input("Choose section: ").strip().upper()
                    selected = [c for c in matching if c.section == section]
                    if selected:
                        print(courses_table(selected))
                        print("Note: browsing another semester/section does not change your official placement.")
                    else:
                        print("Invalid section for that year and semester.")
            elif choice == 12:
                print(service.grade_report(student))
            elif choice == 13:
                print(service.registration_checklist_report(student))
            elif choice in (14, 15):
                request_label = "RE-EXAM" if choice == 14 else "MAKEUP"
                print(f"\nSUBMIT {request_label} REQUEST")
                history = service.registration_history(student)
                registered_codes = sorted({(r.course_code, r.section) for r in history})
                if not registered_codes:
                    print("You need a course registration record before submitting this request.")
                    continue
                print("Previously registered courses:")
                for number, (code, section) in enumerate(registered_codes, 1):
                    course = service.find_course(code, section)
                    title = course.title if course else "Unknown course"
                    print(f"{number}. {code}:{section} - {title}")
                print("0. Cancel")
                selected = ask_number("Choose course: ", range(len(registered_codes) + 1))
                if selected:
                    code, section = registered_codes[selected - 1]
                    assessment = input("Exam/assessment name (optional): ").strip()
                    reason = input("Reason for request: ").strip()
                    if choice == 14:
                        result = service.submit_reexam_request(student, f"{code}:{section}", reason, assessment)
                    else:
                        result = service.submit_makeup_request(student, f"{code}:{section}", reason, assessment)
                    print(result.message)

    while True:
        print("\n========== MEMBER C(solomon ) REGISTRAR SYSTEM ==========")
        print("1. Existing student login (demo IDs: DEMO/001 to DEMO/004; code: 123456)")
        print("2. New student application")
        print("3. Registrar/Admin: review pending applications (LOCAL DEMO ONLY)")
        print("4. Registrar/Admin: review readmission requests (LOCAL DEMO ONLY)")
        print("5. Registrar/Admin: review Re-Exam/Makeup requests (LOCAL DEMO ONLY)")
        print("0. Exit")
        choice = ask_number("Choose: ", (0, 1, 2, 3, 4, 5))

        if choice == 0:
            print("Goodbye.")
            break
        elif choice == 1:
            sid = input("Enter institutional student ID: ").strip().upper()
            name = input("Enter full name: ").strip().capitalize()
            code = input("Enter demo verification code (123456): ").strip()
            result = service.existing_student_login(sid, name, code)
            print(result.message)
            if result.success:
                student = result.data
                print("Student record verified. Continue to the next step.")
                # The official record supplies year, semester and section.
                print(f"Academic placement: Year {student.year}, Semester "
                      f"{student.semester}, Section {student.section}")
                keep_running = student_menu(student)
                if not keep_running:
                    break
        elif choice == 2:
            print("\nNEW STUDENT APPLICATION")
            full_name = input("Full name: ").strip().capitalize()
            phone = input("Phone number: ").strip()
            department = input("Department: ").strip().capitalize()
            year = ask_number("Requested year (1-4): ", (1, 2, 3, 4))
            semester = ask_number("Requested semester (1 or 2): ", (1, 2))
            sections = sorted({c.section for c in courses if c.year == year and c.semester == semester})
            if not sections:
                print("No sample course sections exist for that year/semester.")
                continue
            print("Available sections:", ", ".join(sections))
            section = input("Preferred section: ").strip().upper()
            if section not in sections:
                print("That section is not available for the selected year/semester.")
                continue
            docs = input("Document names (comma separated; demo only): ").strip()
            result = service.submit_new_student_application(
                full_name, phone, department, year,
                [x.strip() for x in docs.split(",") if x.strip()]
            )
            print(result.message)
            if result.success:
                app = result.data
                app.requested_semester = semester
                app.requested_section = section
                print("Application number:", app.application_id)
                print("Application status: PENDING. You cannot register courses until approval.")
        elif choice == 3:
            pending = [a for a in service.applications if a.status == "PENDING"]
            if not pending:
                print("No pending student applications.")
                continue
            for i, app in enumerate(pending, 1):
                print(f"{i}. {app.application_id} | {app.full_name} | "
                      f"{app.department} | Year {app.requested_year} | PENDING")
            selected = ask_number("Select application (0 cancel): ", range(len(pending) + 1))
            if selected:
                app = pending[selected - 1]
                decision = input("Approve or reject? (A/R): ").strip().upper()
                admin_id = input("Admin ID (demo): ").strip()
                if decision == "A":
                    issued_id = input("Institutional ID to issue: ").strip().upper()
                    reviewed = service.review_new_student_application(
                        app.application_id, admin_id, "APPROVE", issued_id,
                        "Approved in local demonstration."
                    )
                    print(reviewed.message)
                    if reviewed.success:
                        # Create a local student record after the simulated approval.
                        student = MockStudent(
                            student_id=issued_id, full_name=app.full_name,
                            year=app.requested_year,
                            semester=getattr(app, "requested_semester", 1),
                            section=getattr(app, "requested_section", "A"),
                            department=app.department
                        )
                        service.add_mock_student(student)
                        print("Student account created in demo. Student may now log in using the issued ID.")
                elif decision == "R":
                    note = input("Reason for rejection: ").strip()
                    print(service.review_new_student_application(
                        app.application_id, admin_id, "REJECT", note=note
                    ).message)
                else:
                    print("Choose A or R.")
        elif choice == 4:
            pending = [r for r in pending_readmissions if r["status"] == "PENDING"]
            if not pending:
                print("No pending readmission requests.")
                continue
            for i, req in enumerate(pending, 1):
                print(f"{i}. {req['student_id']} | {req['name']} | {req['reason']}")
            selected = ask_number("Select request (0 cancel): ", range(len(pending) + 1))
            if selected:
                req = pending[selected - 1]
                decision = input("Approve or reject? (A/R): ").strip().upper()
                req["status"] = "APPROVED" if decision == "A" else "REJECTED" if decision == "R" else "PENDING"
                print("Readmission status:", req["status"])
        elif choice == 5:
            pending = service.pending_course_requests()
            if not pending:
                print("No pending Re-Exam or Makeup requests.")
                continue
            for number, request in enumerate(pending, 1):
                print(f"{number}. {request.request_id} | {request.REQUEST_TYPE} | "
                      f"{request.student_id} | {request.course_code} | {request.status}")
            selected = ask_number("Select request (0 cancel): ", range(len(pending) + 1))
            if selected:
                request = pending[selected - 1]
                decision = input("Approve or reject? (A/R): ").strip().upper()
                admin_id = input("Admin ID (demo): ").strip()
                note = input("Review note (optional): ").strip()
                reviewed = service.review_course_request(
                    request.request_id, admin_id, decision, note
                )
                print(reviewed.message)
