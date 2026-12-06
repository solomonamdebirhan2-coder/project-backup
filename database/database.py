
"""SQLite database access layer for the Registrar Bot.

All SQL queries and database transactions belong here.

Architecture:
    Telegram Bot -> Services -> Database
"""

from pathlib import Path
import sqlite3


class Database:

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = Path(__file__).with_name("university.db")

        self.db_path = Path(db_path)

        if not self.db_path.exists():
            raise FileNotFoundError(
                f"Database file not found: {self.db_path}"
            )

        self.connection = sqlite3.connect(
            str(self.db_path),
            timeout=10
        )
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS verification_codes (
                student_id TEXT PRIMARY KEY,
                code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(student_id)
                    REFERENCES students(student_id)
                    ON DELETE CASCADE
            )
        """)

        self.connection.commit()

    # ======================================================
    # INTERNAL HELPERS
    # ======================================================

    @staticmethod
    def _dict(row):
        return dict(row) if row is not None else None

    @staticmethod
    def _student_id(student_id):
        return str(student_id or "").strip().upper()

    # ======================================================
    # DEPARTMENTS
    # ======================================================

    def get_department(self, department_code="AIT"):
        row = self.connection.execute(
            """
            SELECT *
            FROM departments
            WHERE UPPER(department_code) = UPPER(?)
            """,
            (department_code.strip(),)
        ).fetchone()

        return self._dict(row)

    # ======================================================
    # CURRICULUM
    # ======================================================

    def get_department_courses(
        self,
        department_code="AIT",
        year_level=None,
        semester=None
    ):
        if semester is not None and year_level is None:
            raise ValueError(
                "Choose a year when filtering by semester."
            )

        if year_level is not None and year_level not in (1, 2, 3, 4):
            raise ValueError("Year must be 1, 2, 3, or 4.")

        if semester is not None and semester not in (1, 2):
            raise ValueError("Semester must be 1 or 2.")

        sql = """
            SELECT
                d.department_name,
                cc.year_level,
                cc.semester,
                c.course_id,
                c.course_code,
                c.course_title,
                c.credits,
                cc.course_category
            FROM curriculum_courses cc
            JOIN departments d
                ON d.department_id = cc.department_id
            JOIN courses c
                ON c.course_id = cc.course_id
            WHERE UPPER(d.department_code) = UPPER(?)
        """

        params = [department_code.strip()]

        if year_level is not None:
            sql += " AND cc.year_level = ?"
            params.append(year_level)

        if semester is not None:
            sql += " AND cc.semester = ?"
            params.append(semester)

        sql += """
            ORDER BY
                cc.year_level,
                cc.semester,
                c.course_code
        """

        rows = self.connection.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def format_department_courses(
        self,
        department_code="AIT",
        year_level=None,
        semester=None
    ):
        rows = self.get_department_courses(
            department_code,
            year_level,
            semester
        )

        if not rows:
            return "No curriculum courses are currently entered."

        department = rows[0]["department_name"]

        if year_level and semester:
            heading = (
                f"{department} — Year {year_level}, "
                f"Semester {semester}"
            )
        elif year_level:
            heading = (
                f"{department} — Year {year_level}, both semesters"
            )
        else:
            heading = f"{department} — Complete available curriculum"

        lines = [heading, "-" * len(heading)]
        grouped = {}

        for row in rows:
            key = (row["year_level"], row["semester"])
            grouped.setdefault(key, []).append(row)

        for (year, sem), courses in grouped.items():
            lines.append(f"\nYEAR {year} — SEMESTER {sem}")
            total_credits = 0

            for number, course in enumerate(courses, 1):
                category = (
                    " [ELECTIVE]"
                    if course["course_category"] == "ELECTIVE"
                    else ""
                )

                lines.append(
                    f"{number}. {course['course_code']} | "
                    f"{course['course_title']} | "
                    f"{course['credits']} Cr{category}"
                )

                total_credits += course["credits"]

            lines.append(
                f"Semester credit total: {total_credits}"
            )

        return "\n".join(lines)

    # ======================================================
    # STUDENTS
    # ======================================================

    def get_student(self, student_id):
        row = self.connection.execute(
            """
            SELECT
                s.*,
                d.department_name,
                d.department_code
            FROM students s
            JOIN departments d
                ON d.department_id = s.department_id
            WHERE UPPER(s.student_id) = UPPER(?)
            """,
            (self._student_id(student_id),)
        ).fetchone()

        return self._dict(row)

    def get_student_by_telegram(self, telegram_id):
        row = self.connection.execute(
            """
            SELECT
                s.*,
                d.department_name,
                d.department_code
            FROM students s
            JOIN departments d
                ON d.department_id = s.department_id
            WHERE s.telegram_id = ?
            """,
            (str(telegram_id),)
        ).fetchone()

        return self._dict(row)

    def update_student_telegram(self, student_id, telegram_id):
        cursor = self.connection.execute(
            """
            UPDATE students
            SET telegram_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE UPPER(student_id) = UPPER(?)
              AND telegram_id IS NULL
            """,
            (
                str(telegram_id),
                self._student_id(student_id)
            )
        )

        self.connection.commit()
        return cursor.rowcount > 0

    # ======================================================
    # VERIFICATION CODES
    # ======================================================

    def save_verification_code(
        self,
        student_id,
        code,
        expires_at
    ):
        self.connection.execute(
            """
            INSERT INTO verification_codes (
                student_id,
                code,
                expires_at
            )
            VALUES (?, ?, ?)
            ON CONFLICT(student_id)
            DO UPDATE SET
                code = excluded.code,
                expires_at = excluded.expires_at
            """,
            (
                self._student_id(student_id),
                str(code),
                expires_at
            )
        )

        self.connection.commit()

    def get_verification_code(self, student_id):
        row = self.connection.execute(
            """
            SELECT code, expires_at
            FROM verification_codes
            WHERE UPPER(student_id) = UPPER(?)
            """,
            (self._student_id(student_id),)
        ).fetchone()

        if row is None:
            return None

        return row["code"], row["expires_at"]

    def delete_verification_code(self, student_id):
        self.connection.execute(
            """
            DELETE FROM verification_codes
            WHERE UPPER(student_id) = UPPER(?)
            """,
            (self._student_id(student_id),)
        )

        self.connection.commit()

    # ======================================================
    # ADMINS
    # ======================================================

    def get_admin(self, telegram_id):
        row = self.connection.execute(
            """
            SELECT *
            FROM admins
            WHERE telegram_id = ?
              AND status = 'ACTIVE'
            """,
            (str(telegram_id),)
        ).fetchone()

        return self._dict(row)

    # ======================================================
    # ACADEMIC PERIODS
    # ======================================================

    def get_academic_period(
        self,
        year_level,
        semester,
        academic_year=None
    ):
        sql = """
            SELECT *
            FROM academic_periods
            WHERE year_level = ?
              AND semester = ?
        """

        params = [year_level, semester]

        if academic_year:
            sql += " AND academic_year = ?"
            params.append(academic_year)

        sql += " ORDER BY period_id DESC LIMIT 1"

        row = self.connection.execute(
            sql,
            params
        ).fetchone()

        return self._dict(row)

    def is_registration_open(self, year_level, semester):
        period = self.get_academic_period(
            year_level,
            semester
        )

        return bool(
            period
            and period["registration_open"] == 1
            and period["status"] == "ACTIVE"
        )

    # ======================================================
    # COURSE OFFERINGS
    # ======================================================

    def get_course_offerings(
        self,
        department_code,
        year_level,
        semester,
        section
    ):
        rows = self.connection.execute(
            """
            SELECT
                co.offering_id,
                co.section,
                co.capacity,
                co.enrolled,
                co.status AS offering_status,
                ap.period_id,
                ap.academic_year,
                ap.year_level,
                ap.semester,
                ap.registration_open,
                ap.status AS period_status,
                c.course_id,
                c.course_code,
                c.course_title,
                c.credits,
                c.description,
                i.full_name AS instructor_name
            FROM course_offerings co
            JOIN courses c
                ON c.course_id = co.course_id
            JOIN departments d
                ON d.department_id = c.department_id
            JOIN academic_periods ap
                ON ap.period_id = co.period_id
            LEFT JOIN instructors i
                ON i.instructor_id = co.instructor_id
            WHERE UPPER(d.department_code) = UPPER(?)
              AND ap.year_level = ?
              AND ap.semester = ?
              AND UPPER(co.section) = UPPER(?)
            ORDER BY c.course_code
            """,
            (
                department_code,
                year_level,
                semester,
                section
            )
        ).fetchall()

        return [dict(row) for row in rows]

    def get_offering(self, offering_id):
        row = self.connection.execute(
            """
            SELECT
                co.*,
                c.course_code,
                c.course_title,
                c.credits,
                c.department_id,
                ap.academic_year,
                ap.year_level,
                ap.semester,
                ap.registration_open,
                ap.status AS period_status
            FROM course_offerings co
            JOIN courses c
                ON c.course_id = co.course_id
            JOIN academic_periods ap
                ON ap.period_id = co.period_id
            WHERE co.offering_id = ?
            """,
            (offering_id,)
        ).fetchone()

        return self._dict(row)

    # ======================================================
    # PREREQUISITES
    # ======================================================

    def get_course_prerequisites(self, course_id):
        rows = self.connection.execute(
            """
            SELECT
                required.course_id,
                required.course_code,
                required.course_title
            FROM course_prerequisites cp
            JOIN courses required
                ON required.course_id = cp.required_course_id
            WHERE cp.course_id = ?
            ORDER BY required.course_code
            """,
            (course_id,)
        ).fetchall()

        return [dict(row) for row in rows]

    def get_student_completed_course_codes(self, student_id):
        rows = self.connection.execute(
            """
            SELECT DISTINCT c.course_code
            FROM registrations r
            JOIN course_offerings co
                ON co.offering_id = r.offering_id
            JOIN courses c
                ON c.course_id = co.course_id
            JOIN grades g
                ON g.registration_id = r.registration_id
            WHERE r.student_id = ?
              AND g.result_status = 'PASS'
            """,
            (self._student_id(student_id),)
        ).fetchall()

        return {
            row["course_code"].strip().upper()
            for row in rows
        }

    # ======================================================
    # REGISTRATIONS
    # ======================================================

    def get_student_registrations(
        self,
        student_id,
        active_only=True
    ):
        sql = """
            SELECT
                r.registration_id,
                r.student_id,
                r.offering_id,
                r.registration_date,
                r.registration_type,
                r.status AS registration_status,
                r.dropped_at,
                co.section,
                co.capacity,
                co.enrolled,
                c.course_id,
                c.course_code,
                c.course_title,
                c.credits,
                ap.academic_year,
                ap.year_level,
                ap.semester
            FROM registrations r
            JOIN course_offerings co
                ON co.offering_id = r.offering_id
            JOIN courses c
                ON c.course_id = co.course_id
            JOIN academic_periods ap
                ON ap.period_id = co.period_id
            WHERE r.student_id = ?
        """

        if active_only:
            sql += " AND r.status = 'REGISTERED'"

        sql += """
            ORDER BY
                ap.academic_year DESC,
                ap.year_level,
                ap.semester,
                c.course_code
        """

        rows = self.connection.execute(
            sql,
            (self._student_id(student_id),)
        ).fetchall()

        return [dict(row) for row in rows]

    def get_registration_history(self, student_id):
        return self.get_student_registrations(
            student_id,
            active_only=False
        )

    # ======================================================
    # REGISTER STUDENT
    # ======================================================

    def register_student(
        self,
        student_id,
        offering_id,
        registration_type="CURRENT",
        credit_limit=24
    ):
        sid = self._student_id(student_id)
        kind = str(registration_type or "").strip().upper()

        if not sid:
            return False, "Student ID is required."

        if kind not in ("CURRENT", "RETAKE"):
            return False, "Registration type must be CURRENT or RETAKE."

        try:
            credit_limit = int(credit_limit)

            if credit_limit <= 0:
                return False, "Credit limit must be positive."

        except (TypeError, ValueError):
            return False, "Invalid credit limit."

        try:
            self.connection.execute("BEGIN IMMEDIATE")

            # 1. Find student
            student = self.connection.execute(
                """
                SELECT *
                FROM students
                WHERE student_id = ?
                """,
                (sid,)
            ).fetchone()

            if student is None:
                raise ValueError("Student record was not found.")

            if student["status"] not in ("ACTIVE", "REGISTERED"):
                raise ValueError(
                    "Student is not eligible for registration."
                )

            # 2. Find offering
            offering = self.connection.execute(
                """
                SELECT
                    co.offering_id,
                    co.course_id,
                    co.section,
                    co.capacity,
                    co.enrolled,
                    co.status AS offering_status,
                    c.course_code,
                    c.course_title,
                    c.credits,
                    ap.academic_year,
                    ap.year_level,
                    ap.semester,
                    ap.registration_open,
                    ap.status AS period_status
                FROM course_offerings co
                JOIN courses c
                    ON c.course_id = co.course_id
                JOIN academic_periods ap
                    ON ap.period_id = co.period_id
                WHERE co.offering_id = ?
                """,
                (offering_id,)
            ).fetchone()

            if offering is None:
                raise ValueError("Course offering was not found.")

            # 3. Academic period
            if (
                offering["registration_open"] != 1
                or offering["period_status"] != "ACTIVE"
            ):
                raise ValueError("Registration period is closed.")

            # 4. Offering status and capacity
            if offering["offering_status"] != "OPEN":
                raise ValueError("This course offering is closed.")

            if offering["enrolled"] >= offering["capacity"]:
                raise ValueError("This course offering is full.")

            # 5. Section validation
            if offering["section"].upper() != student["section"].upper():
                raise ValueError(
                    "Course belongs to another student section."
                )

            # 6. Current or retake validation
            if kind == "CURRENT":
                if (
                    offering["year_level"] != student["year"]
                    or offering["semester"] != student["semester"]
                ):
                    raise ValueError(
                        "Course is outside your current year and semester."
                    )

            else:
                if (
                    offering["year_level"],
                    offering["semester"]
                ) >= (
                    student["year"],
                    student["semester"]
                ):
                    raise ValueError(
                        "A retake must belong to a previous semester."
                    )

                previous_attempt = self.connection.execute(
                    """
                    SELECT 1
                    FROM registrations old_r
                    JOIN course_offerings old_co
                        ON old_co.offering_id = old_r.offering_id
                    WHERE old_r.student_id = ?
                      AND old_co.course_id = ?
                    LIMIT 1
                    """,
                    (sid, offering["course_id"])
                ).fetchone()

                if previous_attempt is None:
                    raise ValueError(
                        "You have no previous registration for this retake."
                    )

            # 7. Check existing registration
            previous = self.connection.execute(
                """
                SELECT registration_id, status
                FROM registrations
                WHERE student_id = ?
                  AND offering_id = ?
                """,
                (sid, offering_id)
            ).fetchone()

            if previous and previous["status"] == "REGISTERED":
                raise ValueError(
                    "You are already registered for this course."
                )

            # 8. Prerequisite validation
            prerequisites = self.connection.execute(
                """
                SELECT required.course_code
                FROM course_prerequisites cp
                JOIN courses required
                    ON required.course_id = cp.required_course_id
                WHERE cp.course_id = ?
                """,
                (offering["course_id"],)
            ).fetchall()

            for prerequisite in prerequisites:
                passed = self.connection.execute(
                    """
                    SELECT 1
                    FROM registrations r
                    JOIN course_offerings old_co
                        ON old_co.offering_id = r.offering_id
                    JOIN courses old_course
                        ON old_course.course_id = old_co.course_id
                    JOIN grades g
                        ON g.registration_id = r.registration_id
                    WHERE r.student_id = ?
                      AND UPPER(old_course.course_code) = UPPER(?)
                      AND g.result_status = 'PASS'
                    LIMIT 1
                    """,
                    (sid, prerequisite["course_code"])
                ).fetchone()

                if passed is None:
                    raise ValueError(
                        "Missing prerequisite: "
                        + prerequisite["course_code"]
                    )

            # 9. Calculate registered credits
            current = self.connection.execute(
                """
                SELECT COALESCE(SUM(c.credits), 0) AS total
                FROM registrations r
                JOIN course_offerings co
                    ON co.offering_id = r.offering_id
                JOIN courses c
                    ON c.course_id = co.course_id
                WHERE r.student_id = ?
                  AND r.status = 'REGISTERED'
                """,
                (sid,)
            ).fetchone()

            current_credits = current["total"]
            new_total = current_credits + offering["credits"]

            if new_total > credit_limit:
                raise ValueError(
                    f"Credit limit exceeded: {current_credits} + "
                    f"{offering['credits']} = {new_total}; "
                    f"limit is {credit_limit}."
                )

            # 10. Reactivate or insert registration
            if previous:
                self.connection.execute(
                    """
                    UPDATE registrations
                    SET status = 'REGISTERED',
                        registration_type = ?,
                        registration_date = CURRENT_TIMESTAMP,
                        dropped_at = NULL
                    WHERE registration_id = ?
                    """,
                    (kind, previous["registration_id"])
                )

            else:
                self.connection.execute(
                    """
                    INSERT INTO registrations (
                        student_id,
                        offering_id,
                        registration_type,
                        status
                    )
                    VALUES (?, ?, ?, 'REGISTERED')
                    """,
                    (sid, offering_id, kind)
                )

            # 11. Increase enrolled seats
            cursor = self.connection.execute(
                """
                UPDATE course_offerings
                SET enrolled = enrolled + 1
                WHERE offering_id = ?
                  AND status = 'OPEN'
                  AND enrolled < capacity
                """,
                (offering_id,)
            )

            if cursor.rowcount != 1:
                raise ValueError(
                    "Course became full or closed. Please try again."
                )

            # 12. Commit transaction
            self.connection.commit()

            return True, (
                f"Successfully registered for "
                f"{offering['course_code']} - "
                f"{offering['course_title']}.\n"
                f"Total credits: {new_total}/{credit_limit}."
            )

        except (ValueError, sqlite3.IntegrityError) as error:
            self.connection.rollback()
            return False, str(error)

        except Exception:
            self.connection.rollback()
            raise

    # ======================================================
    # DROP REGISTRATION
    # ======================================================

    def drop_student_registration(self, student_id, offering_id):
        sid = self._student_id(student_id)

        try:
            self.connection.execute("BEGIN IMMEDIATE")

            registration = self.connection.execute(
                """
                SELECT registration_id
                FROM registrations
                WHERE student_id = ?
                  AND offering_id = ?
                  AND status = 'REGISTERED'
                """,
                (sid, offering_id)
            ).fetchone()

            if registration is None:
                raise ValueError(
                    "No active registration found for this course."
                )

            self.connection.execute(
                """
                UPDATE registrations
                SET status = 'DROPPED',
                    dropped_at = CURRENT_TIMESTAMP
                WHERE registration_id = ?
                """,
                (registration["registration_id"],)
            )

            self.connection.execute(
                """
                UPDATE course_offerings
                SET enrolled = CASE
                    WHEN enrolled > 0 THEN enrolled - 1
                    ELSE 0
                END
                WHERE offering_id = ?
                """,
                (offering_id,)
            )

            self.connection.commit()

            return True, "Course dropped successfully."

        except (ValueError, sqlite3.IntegrityError) as error:
            self.connection.rollback()
            return False, str(error)

        except Exception:
            self.connection.rollback()
            raise

    # ======================================================
    # REGISTRATION SLIP
    # ======================================================

    def get_registration_slip_data(self, student_id):
        student = self.get_student(student_id)

        if student is None:
            return None

        registrations = self.get_student_registrations(
            student_id,
            active_only=True
        )

        return {
            "student": student,
            "registrations": registrations
        }

    # ======================================================
    # CLASS SCHEDULE
    # ======================================================

    def get_student_schedule(self, student_id):
        rows = self.connection.execute(
            """
            SELECT
                c.course_code,
                c.course_title,
                co.section,
                cs.day,
                cs.start_time,
                cs.end_time,
                cr.room_name,
                cr.building,
                i.full_name AS instructor_name
            FROM registrations r
            JOIN course_offerings co
                ON co.offering_id = r.offering_id
            JOIN courses c
                ON c.course_id = co.course_id
            LEFT JOIN class_schedules cs
                ON cs.offering_id = co.offering_id
            LEFT JOIN classrooms cr
                ON cr.room_id = cs.room_id
            LEFT JOIN instructors i
                ON i.instructor_id = co.instructor_id
            WHERE r.student_id = ?
              AND r.status = 'REGISTERED'
            ORDER BY
                CASE cs.day
                    WHEN 'Monday' THEN 1
                    WHEN 'Tuesday' THEN 2
                    WHEN 'Wednesday' THEN 3
                    WHEN 'Thursday' THEN 4
                    WHEN 'Friday' THEN 5
                    WHEN 'Saturday' THEN 6
                    WHEN 'Sunday' THEN 7
                    ELSE 8
                END,
                cs.start_time
            """,
            (self._student_id(student_id),)
        ).fetchall()

        return [dict(row) for row in rows]

    # ======================================================
    # GRADES
    # ======================================================

    def get_student_grades(self, student_id):
        rows = self.connection.execute(
            """
            SELECT
                c.course_code,
                c.course_title,
                c.credits,
                g.assignment,
                g.quiz,
                g.mid_exam,
                g.final_exam,
                g.total,
                g.letter_grade,
                g.result_status
            FROM registrations r
            JOIN course_offerings co
                ON co.offering_id = r.offering_id
            JOIN courses c
                ON c.course_id = co.course_id
            JOIN grades g
                ON g.registration_id = r.registration_id
            WHERE r.student_id = ?
            ORDER BY c.course_code
            """,
            (self._student_id(student_id),)
        ).fetchall()

        return [dict(row) for row in rows]

    # ======================================================
    # RE-EXAM AND MAKEUP REQUESTS
    # ======================================================

    def create_course_request(
        self,
        student_id,
        course_code,
        request_type,
        reason
    ):
        sid = self._student_id(student_id)
        code = str(course_code or "").strip()
        kind = str(request_type or "").strip().upper()
        reason = str(reason or "").strip()

        if kind not in ("RE_EXAM", "MAKEUP"):
            return False, "Request type must be RE_EXAM or MAKEUP."

        if not reason:
            return False, "Please provide a reason."

        try:
            self.connection.execute("BEGIN IMMEDIATE")

            student = self.connection.execute(
                """
                SELECT status
                FROM students
                WHERE student_id = ?
                """,
                (sid,)
            ).fetchone()

            if student is None:
                raise ValueError("Student record was not found.")

            if student["status"] not in ("ACTIVE", "REGISTERED"):
                raise ValueError(
                    "Student status does not allow course requests."
                )

            course = self.connection.execute(
                """
                SELECT course_id
                FROM courses
                WHERE UPPER(TRIM(course_code)) = UPPER(TRIM(?))
                """,
                (code,)
            ).fetchone()

            if course is None:
                raise ValueError("Course was not found.")

            previous_registration = self.connection.execute(
                """
                SELECT 1
                FROM registrations r
                JOIN course_offerings co
                    ON co.offering_id = r.offering_id
                WHERE r.student_id = ?
                  AND co.course_id = ?
                LIMIT 1
                """,
                (sid, course["course_id"])
            ).fetchone()

            if previous_registration is None:
                raise ValueError(
                    "You need a registration record for this course "
                    "before submitting an exam request."
                )

            cursor = self.connection.execute(
                """
                INSERT INTO course_requests (
                    student_id,
                    course_id,
                    request_type,
                    reason
                )
                VALUES (?, ?, ?, ?)
                """,
                (sid, course["course_id"], kind, reason)
            )

            request_id = cursor.lastrowid
            self.connection.commit()

            return True, (
                f"{kind.replace('_', ' ').title()} request submitted. "
                f"Request ID: {request_id}. Status: PENDING."
            )

        except (ValueError, sqlite3.IntegrityError) as error:
            self.connection.rollback()
            return False, str(error)

        except Exception:
            self.connection.rollback()
            raise

    def get_student_course_requests(self, student_id):
        rows = self.connection.execute(
            """
            SELECT
                cr.request_id,
                cr.request_type,
                cr.reason,
                cr.status,
                cr.submitted_at,
                cr.review_note,
                c.course_code,
                c.course_title
            FROM course_requests cr
            JOIN courses c
                ON c.course_id = cr.course_id
            WHERE cr.student_id = ?
            ORDER BY cr.submitted_at DESC
            """,
            (self._student_id(student_id),)
        ).fetchall()

        return [dict(row) for row in rows]

    def get_pending_course_requests(self):
        rows = self.connection.execute(
            """
            SELECT
                cr.request_id,
                cr.student_id,
                cr.request_type,
                cr.reason,
                cr.status,
                cr.submitted_at,
                c.course_code,
                c.course_title,
                s.full_name
            FROM course_requests cr
            JOIN courses c
                ON c.course_id = cr.course_id
            JOIN students s
                ON s.student_id = cr.student_id
            WHERE cr.status IN (
                'PENDING',
                'UNDER_REVIEW',
                'NEEDS_INFO'
            )
            ORDER BY cr.submitted_at
            """
        ).fetchall()

        return [dict(row) for row in rows]

    def review_course_request(
        self,
        request_id,
        admin_id,
        decision,
        note=""
    ):
        decision = str(decision or "").strip().upper()

        allowed = {
            "A": "APPROVED",
            "APPROVE": "APPROVED",
            "APPROVED": "APPROVED",
            "R": "REJECTED",
            "REJECT": "REJECTED",
            "REJECTED": "REJECTED",
            "NEEDS_INFO": "NEEDS_INFO"
        }

        new_status = allowed.get(decision)

        if new_status is None:
            return False, (
                "Decision must be APPROVE, REJECT, or NEEDS_INFO."
            )

        try:
            cursor = self.connection.execute(
                """
                UPDATE course_requests
                SET status = ?,
                    reviewed_by = ?,
                    review_note = ?
                WHERE request_id = ?
                  AND status IN (
                      'PENDING',
                      'UNDER_REVIEW',
                      'NEEDS_INFO'
                  )
                """,
                (
                    new_status,
                    admin_id,
                    str(note or "").strip(),
                    request_id
                )
            )

            self.connection.commit()

            if cursor.rowcount == 0:
                return False, (
                    "Request was not found or has already been reviewed."
                )

            return True, (
                f"Request {request_id} updated to {new_status}."
            )

        except sqlite3.IntegrityError as error:
            self.connection.rollback()
            return False, str(error)

    # ======================================================
    # CONNECTION MANAGEMENT
    # ======================================================

    def close(self):
        if self.connection:
            self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
