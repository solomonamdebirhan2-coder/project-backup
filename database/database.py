import json
import sqlite3
from pathlib import Path

from models.user import Student, Admin


class Database:
    def __init__(self, database_path=None):
        if database_path is None:
            database_path = Path(__file__).resolve().parent / "registrar.db"

        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        self.connection = sqlite3.connect(
            self.database_path,
            check_same_thread=False
        )
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")

    def create_tables(self):
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                department TEXT NOT NULL,
                section TEXT NOT NULL,
                telegram_id INTEGER UNIQUE,
                email TEXT,
                year INTEGER DEFAULT 1,
                semester INTEGER DEFAULT 1,
                status TEXT DEFAULT 'ACTIVE'
            )
        """)

        student_columns = {
            row["name"]
            for row in self.connection.execute(
                "PRAGMA table_info(students)"
            ).fetchall()
        }

        student_new_columns = {
            "email": "TEXT",
            "year": "INTEGER DEFAULT 1",
            "semester": "INTEGER DEFAULT 1",
            "status": "TEXT DEFAULT 'ACTIVE'"
        }

        for column_name, column_type in student_new_columns.items():
            if column_name not in student_columns:
                self.connection.execute(
                    f"ALTER TABLE students ADD COLUMN "
                    f"{column_name} {column_type}"
                )

        self.connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            unique_student_telegram
            ON students(telegram_id)
        """)

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                telegram_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                sections TEXT NOT NULL,
                admin_id TEXT UNIQUE
            )
        """)

        admin_columns = {
            row["name"]
            for row in self.connection.execute(
                "PRAGMA table_info(admins)"
            ).fetchall()
        }

        if "admin_id" not in admin_columns:
            self.connection.execute(
                "ALTER TABLE admins ADD COLUMN admin_id TEXT"
            )

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS verification_codes (
                student_id TEXT PRIMARY KEY,
                code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(student_id)
                    REFERENCES students(student_id)
            )
        """)

        self._migrate_courses()
        self._migrate_registrations()

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                request_id TEXT PRIMARY KEY,
                request_type TEXT NOT NULL,
                student_id TEXT NOT NULL,
                section TEXT NOT NULL,
                reason TEXT,
                category TEXT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                history TEXT NOT NULL,
                FOREIGN KEY(student_id)
                    REFERENCES students(student_id)
            )
        """)

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS announcements (
                announcement_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                author TEXT NOT NULL,
                target_section TEXT,
                timestamp TEXT NOT NULL
            )
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS
            registrations_student_index
            ON registrations(student_id)
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS
            requests_student_index
            ON requests(student_id)
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS
            requests_section_index
            ON requests(section)
        """)

        self.connection.commit()

    def _migrate_courses(self):
        course_columns = {
            row["name"]
            for row in self.connection.execute(
                "PRAGMA table_info(courses)"
            ).fetchall()
        }

        if not course_columns:
            self.connection.execute("""
                CREATE TABLE courses (
                    code TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    credits INTEGER NOT NULL,
                    year INTEGER NOT NULL,
                    semester INTEGER NOT NULL,
                    section TEXT NOT NULL,
                    capacity INTEGER NOT NULL,
                    enrolled INTEGER DEFAULT 0,
                    schedule TEXT,
                    instructor TEXT,
                    exam_date TEXT,
                    assignment_due TEXT,
                    status TEXT DEFAULT 'OPEN',
                    coordinator TEXT,
                    materials TEXT,
                    description TEXT,
                    prerequisites TEXT
                )
            """)
            return

        primary_key_columns = [
            row["name"]
            for row in sorted(
                self.connection.execute(
                    "PRAGMA table_info(courses)"
                ).fetchall(),
                key=lambda item: item["pk"]
            )
            if row["pk"] > 0
        ]

        required_columns = {
            "code", "title", "credits", "year", "semester",
            "section", "capacity", "enrolled", "schedule",
            "instructor", "exam_date", "assignment_due",
            "status", "coordinator", "materials",
            "description", "prerequisites"
        }

        if (
            primary_key_columns == ["code"]
            and required_columns.issubset(course_columns)
        ):
            return

        self.connection.commit()

        self.connection.execute("DROP TABLE IF EXISTS courses_new")

        self.connection.execute("""
            CREATE TABLE courses_new (
                code TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                credits INTEGER NOT NULL,
                year INTEGER NOT NULL,
                semester INTEGER NOT NULL,
                section TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                enrolled INTEGER DEFAULT 0,
                schedule TEXT,
                instructor TEXT,
                exam_date TEXT,
                assignment_due TEXT,
                status TEXT DEFAULT 'OPEN',
                coordinator TEXT,
                materials TEXT,
                description TEXT,
                prerequisites TEXT
            )
        """)

        columns_to_copy = [
            "code", "title", "credits", "year", "semester",
            "section", "capacity", "enrolled", "schedule",
            "instructor", "exam_date", "assignment_due",
            "status", "coordinator", "materials",
            "description", "prerequisites"
        ]

        available_columns = [
            column for column in columns_to_copy
            if column in course_columns
        ]

        if "code" not in available_columns:
            raise sqlite3.DatabaseError(
                "Cannot migrate courses: code column is missing."
            )

        if "section" not in available_columns:
            raise sqlite3.DatabaseError(
                "Cannot migrate courses: section column is missing."
            )

        for column in columns_to_copy:
            if column not in available_columns:
                raise sqlite3.DatabaseError(
                    f"Cannot migrate courses: {column} is missing."
                )

        column_list = ", ".join(columns_to_copy)

        self.connection.execute(f"""
            INSERT INTO courses_new ({column_list})
            SELECT {column_list}
            FROM courses
        """)

        self.connection.execute("DROP TABLE courses")
        self.connection.execute(
            "ALTER TABLE courses_new RENAME TO courses"
        )

    def _migrate_registrations(self):
        registration_columns = {
            row["name"]: row
            for row in self.connection.execute(
                "PRAGMA table_info(registrations)"
            ).fetchall()
        }

        if not registration_columns:
            self.connection.execute("""
                CREATE TABLE registrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    course_code TEXT NOT NULL,
                    section TEXT NOT NULL,
                    year INTEGER NOT NULL,
                    semester INTEGER NOT NULL,
                    academic_period TEXT NOT NULL,
                    registration_type TEXT NOT NULL,
                    status TEXT DEFAULT 'ACTIVE',
                    created_at TEXT,
                    dropped_at TEXT,
                    FOREIGN KEY(student_id)
                        REFERENCES students(student_id)
                )
            """)
            return

        academic_period_required = (
            registration_columns.get("academic_period") is not None
            and registration_columns["academic_period"]["notnull"] == 1
        )

        status_default = registration_columns.get("status")

        status_default_correct = (
            status_default is not None
            and str(status_default["dflt_value"]).strip("'\"")
            == "ACTIVE"
        )

        required_columns = {
            "id", "student_id", "course_code", "section",
            "year", "semester", "academic_period",
            "registration_type", "status"
        }

        if (
            academic_period_required
            and status_default_correct
            and required_columns.issubset(registration_columns)
        ):
            return

        self.connection.commit()
        self.connection.execute("PRAGMA foreign_keys = OFF")

        try:
            self.connection.execute(
                "DROP TABLE IF EXISTS registrations_new"
            )

            self.connection.execute("""
                CREATE TABLE registrations_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    course_code TEXT NOT NULL,
                    section TEXT NOT NULL,
                    year INTEGER NOT NULL,
                    semester INTEGER NOT NULL,
                    academic_period TEXT NOT NULL,
                    registration_type TEXT NOT NULL,
                    status TEXT DEFAULT 'ACTIVE',
                    created_at TEXT,
                    dropped_at TEXT,
                    FOREIGN KEY(student_id)
                        REFERENCES students(student_id)
                )
            """)

            old_columns = set(registration_columns)

            required_copy_columns = [
                "student_id", "course_code", "section",
                "year", "semester", "registration_type"
            ]

            for column in required_copy_columns:
                if column not in old_columns:
                    raise sqlite3.DatabaseError(
                        f"Cannot migrate registrations: {column} is missing."
                    )

            academic_period_expression = (
                "COALESCE(academic_period, '')"
                if "academic_period" in old_columns
                else "''"
            )

            status_expression = (
                "CASE "
                "WHEN status = 'REGISTERED' THEN 'ACTIVE' "
                "ELSE COALESCE(status, 'ACTIVE') END"
                if "status" in old_columns
                else "'ACTIVE'"
            )

            id_expression = "id" if "id" in old_columns else "NULL"
            created_expression = (
                "created_at" if "created_at" in old_columns else "NULL"
            )
            dropped_expression = (
                "dropped_at" if "dropped_at" in old_columns else "NULL"
            )

            self.connection.execute(f"""
                INSERT INTO registrations_new (
                    id, student_id, course_code, section,
                    year, semester, academic_period,
                    registration_type, status,
                    created_at, dropped_at
                )
                SELECT
                    {id_expression},
                    student_id,
                    course_code,
                    section,
                    year,
                    semester,
                    {academic_period_expression},
                    registration_type,
                    {status_expression},
                    {created_expression},
                    {dropped_expression}
                FROM registrations
            """)

            self.connection.execute("DROP TABLE registrations")

            self.connection.execute("""
                ALTER TABLE registrations_new
                RENAME TO registrations
            """)

            self.connection.commit()

        except Exception:
            self.connection.rollback()
            raise

        finally:
            self.connection.execute("PRAGMA foreign_keys = ON")

    def add_student(self, student):
        self.connection.execute("""
            INSERT INTO students (
                student_id, full_name, department, section,
                telegram_id, email, year, semester, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            student.student_id,
            student.full_name,
            student.department,
            student.section,
            student.telegram_id,
            student.email,
            student.year,
            student.semester,
            student.status
        ))

        self.connection.commit()

    def save_student(self, student):
        self.connection.execute("""
            INSERT INTO students (
                student_id, full_name, department, section,
                telegram_id, email, year, semester, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id) DO UPDATE SET
                full_name = excluded.full_name,
                department = excluded.department,
                section = excluded.section,
                telegram_id = excluded.telegram_id,
                email = excluded.email,
                year = excluded.year,
                semester = excluded.semester,
                status = excluded.status
        """, (
            student.student_id,
            student.full_name,
            student.department,
            student.section,
            student.telegram_id,
            student.email,
            student.year,
            student.semester,
            student.status
        ))

        self.connection.commit()

    def get_student(self, student_id):
        row = self.connection.execute("""
            SELECT
                student_id, full_name, department, section,
                telegram_id, email, year, semester, status
            FROM students
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        if row is None:
            return None

        return Student(
            full_name=row["full_name"],
            student_id=row["student_id"],
            department=row["department"],
            year=row["year"],
            semester=row["semester"],
            section=row["section"],
            status=row["status"],
            telegram_id=row["telegram_id"],
            email=row["email"]
        )

    def get_student_by_telegram(self, telegram_id):
        row = self.connection.execute("""
            SELECT
                student_id, full_name, department, section,
                telegram_id, email, year, semester, status
            FROM students
            WHERE telegram_id = ?
        """, (telegram_id,)).fetchone()

        if row is None:
            return None

        return Student(
            full_name=row["full_name"],
            student_id=row["student_id"],
            department=row["department"],
            year=row["year"],
            semester=row["semester"],
            section=row["section"],
            status=row["status"],
            telegram_id=row["telegram_id"],
            email=row["email"]
        )

    def update_student_telegram(self, student_id, telegram_id):
        result = self.connection.execute("""
            UPDATE students
            SET telegram_id = ?
            WHERE student_id = ?
        """, (telegram_id, student_id))

        self.connection.commit()
        return result.rowcount > 0

    def get_admin(self, telegram_id):
        row = self.connection.execute("""
            SELECT telegram_id, full_name, sections, admin_id
            FROM admins
            WHERE telegram_id = ?
        """, (telegram_id,)).fetchone()

        if row is None:
            return None

        return Admin(
            admin_id=row["admin_id"],
            full_name=row["full_name"],
            sections=json.loads(row["sections"]),
            telegram_id=row["telegram_id"]
        )

    def add_admin(self, admin):
        self.connection.execute("""
            INSERT OR REPLACE INTO admins (
                telegram_id, full_name, sections, admin_id
            )
            VALUES (?, ?, ?, ?)
        """, (
            admin.telegram_id,
            admin.full_name,
            json.dumps(admin.sections),
            admin.admin_id
        ))

        self.connection.commit()

    def get_admins_for_section(self, section):
        rows = self.connection.execute("""
            SELECT telegram_id, full_name, sections, admin_id
            FROM admins
        """).fetchall()

        admins = []

        for row in rows:
            sections = json.loads(row["sections"])

            if section in sections or str(section) in [
                str(item) for item in sections
            ]:
                admins.append(
                    Admin(
                        admin_id=row["admin_id"],
                        full_name=row["full_name"],
                        sections=sections,
                        telegram_id=row["telegram_id"]
                    )
                )

        return admins

    def save_verification_code(self, student_id, code, expires_at):
        self.connection.execute("""
            INSERT OR REPLACE INTO verification_codes (
                student_id, code, expires_at
            )
            VALUES (?, ?, ?)
        """, (student_id, code, expires_at))

        self.connection.commit()

    def get_verification_code(self, student_id):
        row = self.connection.execute("""
            SELECT code, expires_at
            FROM verification_codes
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        if row is None:
            return None

        return row["code"], row["expires_at"]

    def delete_verification_code(self, student_id):
        self.connection.execute("""
            DELETE FROM verification_codes
            WHERE student_id = ?
        """, (student_id,))

        self.connection.commit()

    def save_course(self, course):
        data = course.to_dict()

        # Safely resolve status to a string value
        raw_status = data.get("status")
        if callable(raw_status):
            status_val = raw_status()
        else:
            status_val = str(raw_status) if raw_status else "OPEN"

        self.connection.execute("""
            INSERT INTO courses (
                code, title, credits, year, semester,
                section, capacity, enrolled, schedule,
                instructor, exam_date, assignment_due,
                status, coordinator, materials,
                description, prerequisites
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                title = excluded.title,
                credits = excluded.credits,
                year = excluded.year,
                semester = excluded.semester,
                section = excluded.section,
                capacity = excluded.capacity,
                enrolled = excluded.enrolled,
                schedule = excluded.schedule,
                instructor = excluded.instructor,
                exam_date = excluded.exam_date,
                assignment_due = excluded.assignment_due,
                status = excluded.status,
                coordinator = excluded.coordinator,
                materials = excluded.materials,
                description = excluded.description,
                prerequisites = excluded.prerequisites
        """, (
            data["code"],
            data["title"],
            data["credits"],
            data["year"],
            data["semester"],
            data["section"],
            data["capacity"],
            data["enrolled"],
            data["schedule"],
            data["instructor"],
            data["exam_date"],
            data["assignment_due"],
            status_val,
            data["coordinator"],
            json.dumps(data["materials"]),
            data["description"],
            json.dumps(data["prerequisites"])
        ))

        self.connection.commit()

    def add_course(self, course):
        self.save_course(course)

    def get_course(self, code, section=None):
        from models.course import Course

        if section:
            row = self.connection.execute("""
                SELECT * FROM courses WHERE code = ? AND section = ?
            """, (code, section)).fetchone()
            
            if row is None:
                row = self.connection.execute("""
                    SELECT * FROM courses WHERE code = ?
                """, (code,)).fetchone()
        else:
            row = self.connection.execute("""
                SELECT * FROM courses WHERE code = ?
            """, (code,)).fetchone()

        if row is None:
            return None

        db_status = row["status"]
        if callable(db_status):
            resolved_status = db_status()
        else:
            resolved_status = str(db_status) if db_status else "OPEN"

        return Course(
            code=row["code"],
            title=row["title"],
            credits=row["credits"],
            capacity=row["capacity"],
            section=row["section"],
            schedule=row["schedule"] or "TBA",
            instructor=row["instructor"] or "TBA",
            exam_date=row["exam_date"] or "TBA",
            assignment_due=row["assignment_due"] or "TBA",
            status=resolved_status,
            year=row["year"],
            semester=row["semester"],
            coordinator=row["coordinator"] or "TBA",
            materials=json.loads(row["materials"] or "[]"),
            description=row["description"] or "",
            prerequisites=json.loads(row["prerequisites"] or "[]"),
            enrolled=row["enrolled"] or 0
        )

    def get_courses(self, section=None, year=None, semester=None, status=None):
        from models.course import Course

        query = "SELECT * FROM courses WHERE 1=1"
        parameters = []

        if section is not None:
            query += " AND section = ?"
            parameters.append(section)

        if year is not None:
            query += " AND year = ?"
            parameters.append(year)

        if semester is not None:
            query += " AND semester = ?"
            parameters.append(semester)

        if status is not None:
            query += " AND status = ?"
            parameters.append(status)

        rows = self.connection.execute(
            query, parameters
        ).fetchall()

        courses = []

        for row in rows:
            db_status = row["status"]
            if callable(db_status):
                resolved_status = db_status()
            else:
                resolved_status = str(db_status) if db_status else "OPEN"

            courses.append(
                Course(
                    code=row["code"],
                    title=row["title"],
                    credits=row["credits"],
                    capacity=row["capacity"],
                    section=row["section"],
                    schedule=row["schedule"] or "TBA",
                    instructor=row["instructor"] or "TBA",
                    exam_date=row["exam_date"] or "TBA",
                    assignment_due=row["assignment_due"] or "TBA",
                    status=resolved_status,
                    year=row["year"],
                    semester=row["semester"],
                    coordinator=row["coordinator"] or "TBA",
                    materials=json.loads(row["materials"] or "[]"),
                    description=row["description"] or "",
                    prerequisites=json.loads(row["prerequisites"] or "[]"),
                    enrolled=row["enrolled"] or 0
                )
            )

        return courses

    def save_registration(self, registration):
        data = registration.to_dict()

        database_status = data["status"]

        if database_status == "REGISTERED":
            database_status = "ACTIVE"

        self.connection.execute("""
            INSERT INTO registrations (
                student_id, course_code, section, year, semester,
                academic_period, registration_type, status,
                created_at, dropped_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["student_id"],
            data["course_code"],
            data["section"],
            data["year"],
            data["semester"],
            data["academic_period"],
            data["registration_type"],
            database_status,
            data["created_at"],
            data["dropped_at"]
        ))

        self.connection.commit()

    def add_registration(self, registration):
        self.save_registration(registration)

    def get_registrations(self, student_id=None):
        from models.registration import Registration

        if student_id is None:
            rows = self.connection.execute("""
                SELECT *
                FROM registrations
                ORDER BY id
            """).fetchall()
        else:
            rows = self.connection.execute("""
                SELECT *
                FROM registrations
                WHERE student_id = ?
                ORDER BY id
            """, (student_id,)).fetchall()

        registrations = []

        for row in rows:
            database_status = row["status"]

            if database_status == "ACTIVE":
                database_status = "REGISTERED"

            registrations.append(
                Registration.from_dict({
                    "student_id": row["student_id"],
                    "course_code": row["course_code"],
                    "section": row["section"],
                    "year": row["year"],
                    "semester": row["semester"],
                    "academic_period": row["academic_period"],
                    "registration_type": row["registration_type"],
                    "status": database_status,
                    "created_at": row["created_at"],
                    "dropped_at": row["dropped_at"]
                })
            )

        return registrations

    def cancel_registrations(self, student_id):
        from datetime import datetime

        result = self.connection.execute("""
            UPDATE registrations
            SET status = 'DROPPED',
                dropped_at = ?
            WHERE student_id = ?
            AND status IN ('ACTIVE', 'REGISTERED')
        """, (datetime.now().isoformat(), student_id))

        self.connection.commit()
        return result.rowcount

    def save_request(self, request):
        data = request.to_record()

        self.connection.execute("""
            INSERT INTO requests (
                request_id, request_type, student_id, section,
                reason, category, status, created_at, updated_at, history
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(request_id) DO UPDATE SET
                request_type = excluded.request_type,
                student_id = excluded.student_id,
                section = excluded.section,
                reason = excluded.reason,
                category = excluded.category,
                status = excluded.status,
                updated_at = excluded.updated_at,
                history = excluded.history
        """, (
            data["request_id"],
            data["request_type"],
            data["student_id"],
            data["section"],
            data.get("reason", ""),
            data.get("category"),
            data["status"],
            data["created_at"],
            data["updated_at"],
            json.dumps(data["history"])
        ))

        self.connection.commit()
        return request

    def get_request(self, request_id):
        from models.request import request_from_record

        row = self.connection.execute("""
            SELECT *
            FROM requests
            WHERE request_id = ?
        """, (request_id,)).fetchone()

        if row is None:
            return None

        return request_from_record({
            "request_id": row["request_id"],
            "request_type": row["request_type"],
            "student_id": row["student_id"],
            "section": row["section"],
            "reason": row["reason"],
            "category": row["category"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "history": json.loads(row["history"])
        })

    def get_requests_by_student(self, student_id):
        rows = self.connection.execute("""
            SELECT request_id
            FROM requests
            WHERE student_id = ?
            ORDER BY created_at DESC
        """, (student_id,)).fetchall()

        return [
            self.get_request(row["request_id"])
            for row in rows
        ]

    def get_requests_for_sections(self, sections):
        if not sections:
            return []

        sections = [str(section) for section in sections]
        placeholders = ",".join("?" for _ in sections)

        query = f"""
            SELECT request_id
            FROM requests
            WHERE section IN ({placeholders})
            AND status NOT IN ('APPROVED', 'REJECTED')
            ORDER BY created_at DESC
        """

        rows = self.connection.execute(
            query, sections
        ).fetchall()

        return [
            self.get_request(row["request_id"])
            for row in rows
        ]

    def save_announcement(self, announcement):
        self.connection.execute("""
            INSERT OR REPLACE INTO announcements (
                announcement_id, title, content, author,
                target_section, timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            announcement.announcement_id,
            announcement.title,
            announcement.content,
            announcement.author,
            announcement.target_section,
            announcement.timestamp.isoformat()
        ))

        self.connection.commit()

    def get_announcements(self, section=None):
        from models.announcement import Announcement
        from datetime import datetime

        if section is None:
            rows = self.connection.execute("""
                SELECT *
                FROM announcements
                ORDER BY timestamp DESC
            """).fetchall()
        else:
            rows = self.connection.execute("""
                SELECT *
                FROM announcements
                WHERE target_section IS NULL
                OR target_section = ?
                ORDER BY timestamp DESC
            """, (section,)).fetchall()

        announcements = []

        for row in rows:
            announcements.append(
                Announcement(
                    announcement_id=row["announcement_id"],
                    title=row["title"],
                    content=row["content"],
                    author=row["author"],
                    target_section=row["target_section"],
                    timestamp=datetime.fromisoformat(row["timestamp"])
                )
            )

        return announcements

    def drop_student_course(self, student_id, course_code):
        from datetime import datetime
        try:
            # 1. Update registration status
            result = self.connection.execute("""
                UPDATE registrations
                SET status = 'DROPPED',
                    dropped_at = ?
                WHERE student_id = ?
                AND course_code = ?
                AND status IN ('ACTIVE', 'REGISTERED')
            """, (datetime.now().isoformat(), student_id, course_code))
            
            if result.rowcount == 0:
                return False

            # 2. Decrement the course enrolled count safely
            self.connection.execute("""
                UPDATE courses
                SET enrolled = MAX(0, enrolled - 1)
                WHERE code = ?
            """, (course_code,))

            self.connection.commit()
            return True
        except Exception as e:
            self.connection.rollback()
            return False

    def close(self):
        self.connection.close()