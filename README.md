# Member C – Course Registration and Academic Information

This project is the multi-file version of the supplied one-file prototype. The original workflows are retained, but the code is separated into modules so the team can integrate Member C's work.

## 1. Folder map

```text
member_c_course_registration/
├── main.py                         # Main launcher (recommended)
├── START_DEMO.bat                  # Windows double-click launcher
├── START_COURSES.bat               # Windows course-menu launcher
├── RUN_TESTS.bat                   # Windows test launcher
├── run_demo.py                     # Same launcher with command options
├── run_tests.py                    # Test runner
├── config.py                       # Editable demo settings
├── models/
│   ├── course.py                   # Course
│   ├── registration.py             # Registration
│   ├── request_course.py           # ReExamRequest, MakeupRequest, temporary base
│   ├── result.py                   # Temporary Result placeholder
│   └── demo_support.py             # MockStudent and StudentApplication (demo only)
├── services/
│   ├── registration_service.py     # RegistrationService and academic business rules
│   ├── academic_system.py          # Original standalone JSON-backed demo workflow
│   └── course_catalog.py           # Curriculum filtering and table display functions
├── data/
│   └── sample_courses.py           # Sample curriculum rows (not official data)
├── bot/
│   └── academic_screens.py         # Framework-independent Telegram screen builders
├── demo/
│   ├── console_demo.py              # Full student registrar demo
│   └── course_catalog_demo.py       # Original curriculum/course menu
└── tests/
    └── test_member_c.py             # Automated tests
```

## 2. The five classes you own

| Class | File | Responsibility |
|---|---|---|
| `Course` | `models/course.py` | Course details, sections, credits, seats, prerequisites, open/closed status |
| `Registration` | `models/registration.py` | One student's course registration and drop history |
| `RegistrationService` | `services/registration_service.py` | Eligibility, register/drop, slip, schedule, grades, checklist and course requests |
| `ReExamRequest` | `models/request_course.py` | Student request for a re-examination |
| `MakeupRequest` | `models/request_course.py` | Student request for a make-up assessment/exam |

The helpers in `models/demo_support.py` and `models/result.py` are temporary mock/demo classes, not additional assigned Member C ownership.

## 3. How to run it (Windows 11 / VS Code)

1. Extract the ZIP file.
2. In VS Code choose **File → Open Folder** and select the `member_c_course_registration` folder.
3. Open **Terminal → New Terminal**. Make sure the terminal path ends with `member_c_course_registration`.
4. Run one of these commands from that project folder:

```powershell
# Full student registrar workflow (recommended)
python main.py

# Original curriculum and course-management menu
python main.py courses

# Run every automated test
python main.py test
```

The equivalent commands using `run_demo.py` are `python run_demo.py`, `python run_demo.py courses`, and `python run_demo.py test`. You can also double-click `START_DEMO.bat`, `START_COURSES.bat`, or `RUN_TESTS.bat` from Windows Explorer.

**Important:** Do not run `models/course.py`, `models/registration.py`, or `services/registration_service.py` directly. They are imported modules, not program entry points. Start the application with `main.py` from the project root.

## 4. Full student registrar demo

The normal command `python main.py` opens the student registrar workflow. It includes:

- Existing student login using a mock student ID and verification code.
- New student application and local admin approval/ID issuance simulation.
- Student menu for registration status, current-semester registration, add/drop, exam schedule, readmission request, registration slip, class schedule, registration history, retake courses, curriculum browsing, grades and checklist.
- Re-Exam and Makeup requests, plus a local admin review menu.

Demo student accounts (use exact names; verification code is `123456`):

| Student ID | Full name |
|---|---|
| `DEMO/001` | Demo Student One |
| `DEMO/002` | Demo Student Two |
| `DEMO/003` | Demo Student Three |
| `DEMO/004` | Demo Student Four |

The demo has a sample grade preloaded for Demo Student One and Demo Student Two. Student/application/request data in this workflow is held in memory and resets when the program closes.

## 5. Original course-catalogue menu

Run `python main.py courses` to open the separate course-management menu that was in the original one-file script. It contains:

1. Semester curriculum
2. Full-year curriculum
3. All four years
4. Course details
5. Create a demo student
6. Select a student
7. Register a course
8. Drop a course
9. Registration slip
10. Schedule
11. Admin open/close course (demo only)
12. Admin update course details (demo only)
13. Search courses

This mode saves its mock data to `data/course_state.json`. That file is created automatically after a student/course change. It is ignored by Git because it contains local demo data.

## 6. Telegram screens

`bot/academic_screens.py` prepares Telegram-compatible text and inline-keyboard button data for **Registration, Add / Drop, Registration Slip, Schedule, Grades, Checklist, Re-Exam and Makeup**. These are screen builders only; they are not live Telegram handlers. The bot handlers must call `RegistrationService`, and the bot layer must not access the Database directly.

## 7. Team integration boundaries

### Member B – Database and shared models

- `RegistrationService` currently uses in-memory lists/dictionaries for registrations, grades, applications and requests.
- Replace these local stores with Member B's agreed Database methods during integration.
- `models/result.py` is a temporary `Result` placeholder. Import Member B's shared `Result` class when its path and constructor are agreed.
- `models/demo_support.py` contains `MockStudent`, not the final shared `Student` class. Map the exact shared field names at integration.

### Member D – shared Request base class

- `models/request_course.py` currently has `LocalCourseRequest` only so Re-Exam and Makeup can run in isolation.
- When Member D provides the shared `Request` class and contract, make `ReExamRequest` and `MakeupRequest` inherit from it and remove the temporary duplicate base.

### Academic policy and data

- `data/sample_courses.py` contains illustrative test records, not verified official curriculum information.
- `config.py` contains demo values (`MAX_YEAR`, `MAX_CREDITS`, `ACADEMIC_PERIOD`). Confirm actual rules with the registrar before changing them or using real records.
- The local admin screens have no authentication and must not be used for production access.

## 8. Test checklist

The tests cover course capacity and encapsulation, course serialization, student eligibility, registration and drop rules, credit limits, registration history, slip, schedule, mock grades, checklist, Re-Exam/Makeup requests, Telegram screen builders, and the original JSON-backed course menu.
