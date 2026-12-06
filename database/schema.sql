PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
 department_id INTEGER PRIMARY KEY AUTOINCREMENT,
 department_code TEXT NOT NULL UNIQUE,
 department_name TEXT NOT NULL UNIQUE,
 description TEXT
);
CREATE TABLE IF NOT EXISTS academic_periods (
 period_id INTEGER PRIMARY KEY AUTOINCREMENT,
 academic_year TEXT NOT NULL,
 year_level INTEGER NOT NULL CHECK(year_level BETWEEN 1 AND 4),
 semester INTEGER NOT NULL CHECK(semester IN (1,2)),
 registration_open INTEGER NOT NULL DEFAULT 0 CHECK(registration_open IN (0,1)),
 status TEXT NOT NULL DEFAULT 'PLANNED' CHECK(status IN ('PLANNED','ACTIVE','CLOSED')),
 UNIQUE(academic_year,year_level,semester)
);
CREATE TABLE IF NOT EXISTS students (
 student_id TEXT PRIMARY KEY,
 full_name TEXT NOT NULL,
 gender TEXT,
 email TEXT UNIQUE,
 phone TEXT,
 department_id INTEGER NOT NULL,
 year INTEGER NOT NULL CHECK(year BETWEEN 1 AND 4),
 semester INTEGER NOT NULL CHECK(semester IN (1,2)),
 section TEXT NOT NULL CHECK(section IN ('A','B')),
 status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('PENDING','ACTIVE','INACTIVE','SUSPENDED','GRADUATED','WITHDRAWN')),
 telegram_id TEXT UNIQUE,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(department_id) REFERENCES departments(department_id)
);
CREATE TABLE IF NOT EXISTS instructors (
 instructor_id INTEGER PRIMARY KEY AUTOINCREMENT,
 employee_id TEXT NOT NULL UNIQUE,
 full_name TEXT NOT NULL,
 email TEXT UNIQUE,
 phone TEXT,
 department_id INTEGER NOT NULL,
 specialization TEXT,
 status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE','INACTIVE')),
 FOREIGN KEY(department_id) REFERENCES departments(department_id)
);
CREATE TABLE IF NOT EXISTS admins (
 admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
 full_name TEXT NOT NULL,
 telegram_id TEXT UNIQUE,
 email TEXT UNIQUE,
 role TEXT NOT NULL CHECK(role IN ('SUPER_ADMIN','REGISTRAR','DEPARTMENT_ADMIN')),
 department_id INTEGER,
 status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE','INACTIVE')),
 FOREIGN KEY(department_id) REFERENCES departments(department_id)
);
CREATE TABLE IF NOT EXISTS courses (
 course_id INTEGER PRIMARY KEY AUTOINCREMENT,
 course_code TEXT NOT NULL UNIQUE,
 course_title TEXT NOT NULL,
 credits INTEGER NOT NULL CHECK(credits > 0),
 description TEXT,
 department_id INTEGER NOT NULL,
 FOREIGN KEY(department_id) REFERENCES departments(department_id)
);
-- Official programme map: lets a user browse the curriculum without needing
-- a student registration or a particular section offering.
CREATE TABLE IF NOT EXISTS curriculum_courses (
 curriculum_course_id INTEGER PRIMARY KEY AUTOINCREMENT,
 course_id INTEGER NOT NULL,
 department_id INTEGER NOT NULL,
 year_level INTEGER NOT NULL CHECK(year_level BETWEEN 1 AND 4),
 semester INTEGER NOT NULL CHECK(semester IN (1,2)),
 course_category TEXT NOT NULL DEFAULT 'REQUIRED'
   CHECK(course_category IN ('REQUIRED','ELECTIVE')),
 UNIQUE(department_id,year_level,semester,course_id),
 FOREIGN KEY(course_id) REFERENCES courses(course_id),
 FOREIGN KEY(department_id) REFERENCES departments(department_id)
);
CREATE TABLE IF NOT EXISTS course_prerequisites (
 prerequisite_id INTEGER PRIMARY KEY AUTOINCREMENT,
 course_id INTEGER NOT NULL,
 required_course_id INTEGER NOT NULL,
 CHECK(course_id <> required_course_id),
 UNIQUE(course_id,required_course_id),
 FOREIGN KEY(course_id) REFERENCES courses(course_id),
 FOREIGN KEY(required_course_id) REFERENCES courses(course_id)
);
CREATE TABLE IF NOT EXISTS course_offerings (
 offering_id INTEGER PRIMARY KEY AUTOINCREMENT,
 course_id INTEGER NOT NULL,
 period_id INTEGER NOT NULL,
 instructor_id INTEGER,
 section TEXT NOT NULL CHECK(section IN ('A','B')),
 capacity INTEGER NOT NULL CHECK(capacity > 0),
 enrolled INTEGER NOT NULL DEFAULT 0 CHECK(enrolled >= 0 AND enrolled <= capacity),
 status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN','CLOSED')),
 UNIQUE(course_id,period_id,section),
 FOREIGN KEY(course_id) REFERENCES courses(course_id),
 FOREIGN KEY(period_id) REFERENCES academic_periods(period_id),
 FOREIGN KEY(instructor_id) REFERENCES instructors(instructor_id)
);
CREATE TABLE IF NOT EXISTS registrations (
 registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
 student_id TEXT NOT NULL,
 offering_id INTEGER NOT NULL,
 registration_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 registration_type TEXT NOT NULL DEFAULT 'CURRENT' CHECK(registration_type IN ('CURRENT','RETAKE')),
 status TEXT NOT NULL DEFAULT 'REGISTERED' CHECK(status IN ('REGISTERED','DROPPED')),
 dropped_at TEXT,
 UNIQUE(student_id,offering_id),
 FOREIGN KEY(student_id) REFERENCES students(student_id),
 FOREIGN KEY(offering_id) REFERENCES course_offerings(offering_id)
);
CREATE TABLE IF NOT EXISTS grades (
 grade_id INTEGER PRIMARY KEY AUTOINCREMENT,
 registration_id INTEGER NOT NULL UNIQUE,
 assignment REAL DEFAULT 0 CHECK(assignment BETWEEN 0 AND 100),
 quiz REAL DEFAULT 0 CHECK(quiz BETWEEN 0 AND 100),
 mid_exam REAL DEFAULT 0 CHECK(mid_exam BETWEEN 0 AND 100),
 final_exam REAL DEFAULT 0 CHECK(final_exam BETWEEN 0 AND 100),
 total REAL CHECK(total BETWEEN 0 AND 100),
 letter_grade TEXT,
 result_status TEXT DEFAULT 'PENDING' CHECK(result_status IN ('PENDING','PASS','FAIL')),
 FOREIGN KEY(registration_id) REFERENCES registrations(registration_id)
);
CREATE TABLE IF NOT EXISTS classrooms (
 room_id INTEGER PRIMARY KEY AUTOINCREMENT,
 room_name TEXT NOT NULL UNIQUE,
 building TEXT,
 capacity INTEGER NOT NULL CHECK(capacity > 0)
);
CREATE TABLE IF NOT EXISTS class_schedules (
 schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
 offering_id INTEGER NOT NULL,
 room_id INTEGER,
 day TEXT NOT NULL CHECK(day IN ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')),
 start_time TEXT NOT NULL,
 end_time TEXT NOT NULL,
 CHECK(start_time < end_time),
 FOREIGN KEY(offering_id) REFERENCES course_offerings(offering_id),
 FOREIGN KEY(room_id) REFERENCES classrooms(room_id)
);
CREATE TABLE IF NOT EXISTS exam_schedules (
 exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
 offering_id INTEGER NOT NULL,
 room_id INTEGER,
 exam_type TEXT NOT NULL CHECK(exam_type IN ('QUIZ','MIDTERM','FINAL','RE_EXAM')),
 exam_date TEXT NOT NULL,
 start_time TEXT NOT NULL,
 end_time TEXT NOT NULL,
 FOREIGN KEY(offering_id) REFERENCES course_offerings(offering_id),
 FOREIGN KEY(room_id) REFERENCES classrooms(room_id)
);
CREATE TABLE IF NOT EXISTS course_requests (
 request_id INTEGER PRIMARY KEY AUTOINCREMENT,
 student_id TEXT NOT NULL,
 course_id INTEGER NOT NULL,
 request_type TEXT NOT NULL CHECK(request_type IN ('RE_EXAM','MAKEUP')),
 reason TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','UNDER_REVIEW','APPROVED','REJECTED','NEEDS_INFO')),
 submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 reviewed_by INTEGER,
 review_note TEXT,
 FOREIGN KEY(student_id) REFERENCES students(student_id),
 FOREIGN KEY(course_id) REFERENCES courses(course_id),
 FOREIGN KEY(reviewed_by) REFERENCES admins(admin_id)
);
CREATE TABLE IF NOT EXISTS announcements (
 announcement_id INTEGER PRIMARY KEY AUTOINCREMENT,
 title TEXT NOT NULL,
 message TEXT NOT NULL,
 department_id INTEGER,
 created_by INTEGER,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(department_id) REFERENCES departments(department_id),
 FOREIGN KEY(created_by) REFERENCES admins(admin_id)
);
CREATE TABLE IF NOT EXISTS student_profile_history (
 history_id INTEGER PRIMARY KEY AUTOINCREMENT,
 student_id TEXT NOT NULL,
 changed_field TEXT NOT NULL,
 old_value TEXT,
 new_value TEXT,
 changed_by TEXT NOT NULL,
 changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(student_id) REFERENCES students(student_id)
);

CREATE INDEX IF NOT EXISTS idx_students_academic ON students(department_id,year,semester,section);
CREATE INDEX IF NOT EXISTS idx_curriculum_lookup ON curriculum_courses(department_id,year_level,semester);
CREATE INDEX IF NOT EXISTS idx_offerings_period ON course_offerings(period_id,section);
CREATE INDEX IF NOT EXISTS idx_registrations_student ON registrations(student_id,status);
