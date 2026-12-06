"""Interactive course-catalogue mode retained from the original one-file code."""

import json
from pathlib import Path

from config import MAX_YEAR
from services.academic_system import AcademicSystem, DATA_FILE
from services.course_catalog import (
    courses_table,
    curriculum_view,
    filter_courses,
    full_curriculum_view,
    year_view,
)


def ask_number(prompt, allowed):
    allowed = tuple(allowed)
    while True:
        answer = input(prompt).strip()
        if answer.isdigit() and int(answer) in allowed:
            return int(answer)
        print("Choose one of:", ", ".join(map(str, allowed)))


def choose_course(items):
    if not items:
        print("No matching courses.")
        return None
    for number, course in enumerate(items, 1):
        print(f"{number}. {course}")
    print("0. Cancel")
    selected = ask_number("Select course: ", range(len(items) + 1))
    return items[selected - 1] if selected else None


def ask_section(courses):
    sections = sorted({course.section for course in courses})
    print("0. All sections")
    for number, section in enumerate(sections, 1):
        print(f"{number}. Section {section}")
    selected = ask_number("Section: ", range(len(sections) + 1))
    return sections[selected - 1] if selected else None


def main(data_path=DATA_FILE):
    """Run the original curriculum/student menu with separated modules."""
    try:
        system = AcademicSystem.load(data_path)
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as error:
        print(f"Cannot load saved data: {error}. Fix or back up {data_path}; no reset performed.")
        return

    student_id = None
    while True:
        print("\n=== MEMBER C: ACADEMIC COURSE SYSTEM ===")
        menu = [
            "Semester curriculum", "Full year curriculum", "All 4 years",
            "Course details", "Create demo student", "Select student",
            "Register course", "Drop course", "My registration slip",
            "My schedule", "Admin: open/close course",
            "Admin: update course details", "Search courses",
        ]
        for number, label in enumerate(menu, 1):
            print(f"{number:>2}. {label}")
        print(" 0. Exit")
        print("Current student:", student_id or "None")
        choice = ask_number("Choice: ", range(14))
        if choice == 0:
            print("Goodbye.")
            return

        try:
            courses = list(system.courses.values())
            if choice in (1, 2, 3):
                year = ask_number(f"Year (1-{MAX_YEAR}): ", range(1, MAX_YEAR + 1)) if choice != 3 else None
                semester = ask_number("Semester (1 or 2): ", (1, 2)) if choice == 1 else None
                section = ask_section(courses)
                if choice == 1:
                    print(curriculum_view(courses, year, semester, section))
                elif choice == 2:
                    print(year_view(courses, year, section))
                else:
                    print(full_curriculum_view(courses, section))

            elif choice == 4:
                course = choose_course(courses)
                if course:
                    print(course.details())

            elif choice == 5:
                new_id = input("Student ID: ")
                name = input("Student name: ")
                year = ask_number("Year: ", range(1, MAX_YEAR + 1))
                semester = ask_number("Semester: ", (1, 2))
                section = ask_section(courses)
                if not section:
                    raise ValueError("Choose a specific section")
                system.add_student(new_id, name, year, semester, section)
                student_id = new_id.strip().upper()
                system.save(data_path)
                print("Demo student created and selected.")

            elif choice == 6:
                new_id = input("Existing student ID: ").strip().upper()
                student = system.student(new_id)
                student_id = new_id
                print(f"Selected: {student['name']}")

            elif choice in (7, 8, 9, 10):
                if not student_id:
                    print("Create or select a student first.")
                    continue
                student = system.student(student_id)
                if choice == 7:
                    available = filter_courses(
                        courses, student["year"], student["semester"], student["section"]
                    )
                    course = choose_course(available)
                    if course:
                        print(system.register(student_id, course.key))
                        system.save(data_path)
                elif choice == 8:
                    registered = [system.courses[key] for key in student["registrations"]]
                    course = choose_course(registered)
                    if course:
                        print(system.drop(student_id, course.key))
                        system.save(data_path)
                elif choice == 9:
                    print(system.slip(student_id))
                else:
                    print(system.schedule(student_id))

            elif choice == 11:
                print("DEMO ADMIN MODE: no authentication; connect Member B AuthService before deployment.")
                course = choose_course(courses)
                if course:
                    action = ask_number("1 Open | 2 Close | 0 Cancel: ", (0, 1, 2))
                    if action == 1:
                        course.open_course()
                    elif action == 2:
                        course.close_course()
                    if action:
                        system.save(data_path)
                        print("Updated:", course)

            elif choice == 12:
                print("DEMO ADMIN MODE: no authentication; connect Member B AuthService before deployment.")
                course = choose_course(courses)
                if course:
                    action = ask_number(
                        "1 Instructor | 2 Coordinator | 3 Schedule | 4 Exam | "
                        "5 Assignment | 6 Add material | 0 Cancel: ",
                        range(7),
                    )
                    if action:
                        value = input("New value: ").strip()
                        if not value:
                            raise ValueError("Value cannot be empty")
                        if action == 6:
                            course.add_material(value)
                        else:
                            attribute = {
                                1: "instructor", 2: "coordinator", 3: "schedule",
                                4: "exam_date", 5: "assignment_due",
                            }[action]
                            setattr(course, attribute, value)
                        system.save(data_path)
                        print(course.details())

            elif choice == 13:
                term = input("Search code/title/instructor: ").strip().lower()
                found = [
                    course for course in courses
                    if term in (course.code + " " + course.title + " " + course.instructor).lower()
                ]
                print(courses_table(found) if found else "No matches.")

        except (ValueError, KeyError, OSError) as error:
            print("Error:", error)
