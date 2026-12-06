"""Seed the database with the user's supplied AI Technology curriculum.

The curriculum data below is copied from the text supplied in chat.
Year 1 has no courses because the user did not provide Year 1 records.
"""
from database import Database

CURRICULUM = [('AITe2061', 'Object-oriented Python Programming', 3, 2, 1, 'REQUIRED'), ('Stat2010', 'Statistics and probability', 3, 2, 1, 'REQUIRED'), ('Math2041', 'Linear Algebra', 3, 2, 1, 'REQUIRED'), ('AITec2031', 'Introduction to Data Science', 3, 2, 1, 'REQUIRED'), ('AITe2081', 'Database systems', 3, 2, 1, 'REQUIRED'), ('AITe2041', 'Fundamentals of Artificial Intelligence', 3, 2, 1, 'REQUIRED'), ('AITe2072', 'Data Structure and Algorithm', 3, 2, 2, 'REQUIRED'), ('AITe.2052', 'Machine Learning', 3, 2, 2, 'REQUIRED'), ('FLEn.2011', 'Technical Report Writing Skills', 2, 2, 2, 'REQUIRED'), ('MATH 2012', 'Discrete Mathematics', 3, 2, 2, 'REQUIRED'), ('GlTr.2011', 'Global Trends', 2, 2, 2, 'REQUIRED'), ('MATH.2012', 'Applied Mathematics-II', 4, 2, 2, 'REQUIRED'), ('ENT 3012', 'ENTREPRENEURSHIP', 3, 3, 1, 'REQUIRED'), ('Math.2062', 'Linear Optimization', 3, 3, 1, 'REQUIRED'), ('AITe3031', 'Web Design and Programming', 3, 3, 1, 'REQUIRED'), ('AITe.3033', 'Operating systems', 3, 3, 1, 'REQUIRED'), ('AITe3051', 'Deep learning', 3, 3, 1, 'REQUIRED'), ('AITe.3035', 'Data communication and computer networking', 3, 3, 1, 'REQUIRED'), ('Econ.3011', 'Economics', 3, 3, 2, 'REQUIRED'), ('AITe.3072', 'Data Engineering for AI', 3, 3, 2, 'REQUIRED'), ('AITe.3032', 'Software Engineering for AI', 3, 3, 2, 'REQUIRED'), ('AITe.3034', 'introduction to Cyber Security', 3, 3, 2, 'REQUIRED'), ('AITe3112', 'Internship', 3, 3, 2, 'REQUIRED'), ('Hist.1012', 'History of Ethiopia and the Horn', 3, 3, 2, 'REQUIRED'), ('AITe.4111', 'Research Design and Methods for AI', 2, 4, 1, 'REQUIRED'), ('AITe.4091', 'Responsible AI', 2, 4, 1, 'REQUIRED'), ('AITe4093', 'Computer Vision', 3, 4, 1, 'REQUIRED'), ('AITe.412x', 'Elective', 3, 4, 1, 'ELECTIVE'), ('AITe.4051', 'Reinforcement Learning', 3, 4, 1, 'REQUIRED'), ('AITe.4113', 'AI Capstone Project -I', 2, 4, 1, 'REQUIRED'), ('AITe.4041', 'Generative AI', 3, 4, 1, 'REQUIRED'), ('AITe.4092', 'Natural Language Processing (NLP)', 3, 4, 2, 'REQUIRED'), ('AITe4112', 'AI Capstone Project II', 4, 4, 2, 'REQUIRED'), ('AITe4102', 'UI and UX design for AI', 2, 4, 2, 'REQUIRED'), ('AITe.4042', 'Robotics and Intelligent Systems', 3, 4, 2, 'REQUIRED'), ('AITe.4044', 'Artificial Intelligence Agent Design', 3, 4, 2, 'REQUIRED'), ('AITe.412x', 'Elective', 3, 4, 2, 'ELECTIVE')]

def seed(db_path="university.db"):
    with Database(db_path) as db:
        db.initialize()
        conn = db.connection
        with conn:
            conn.execute(
                "INSERT OR IGNORE INTO departments(department_code, department_name) VALUES ('AIT', 'Artificial Intelligence Technology')"
            )
            department_id = conn.execute(
                "SELECT department_id FROM departments WHERE department_code='AIT'"
            ).fetchone()[0]

            for year in range(1, 5):
                for semester in (1, 2):
                    conn.execute(
                        """INSERT OR IGNORE INTO academic_periods
                           (academic_year, year_level, semester, status)
                           VALUES ('2026/2027', ?, ?, 'PLANNED')""",
                        (year, semester)
                    )

            # Insert catalogue courses and semester mappings.
            for code, title, credits, year, semester, category in CURRICULUM:
                conn.execute(
                    """INSERT OR IGNORE INTO courses
                       (course_code, course_title, credits, department_id)
                       VALUES (?, ?, ?, ?)""",
                    (code, title, credits, department_id)
                )
                course_id = conn.execute(
                    "SELECT course_id FROM courses WHERE course_code=?", (code,)
                ).fetchone()[0]
                conn.execute(
                    """INSERT OR IGNORE INTO curriculum_courses
                       (course_id, department_id, year_level, semester, course_category)
                       VALUES (?, ?, ?, ?, ?)""",
                    (course_id, department_id, year, semester, category)
                )

            # Section A and B offerings are generated for supplied semesters only.
            instructor_id = None
            for year, semester in sorted({(x[3],x[4]) for x in CURRICULUM}):
                period_id = conn.execute(
                    """SELECT period_id FROM academic_periods
                       WHERE academic_year='2026/2027' AND year_level=? AND semester=?""",
                    (year, semester)
                ).fetchone()[0]
                course_ids = conn.execute(
                    """SELECT course_id FROM curriculum_courses
                       WHERE department_id=? AND year_level=? AND semester=?""",
                    (department_id, year, semester)
                ).fetchall()
                for item in course_ids:
                    for section in ("A","B"):
                        conn.execute(
                            """INSERT OR IGNORE INTO course_offerings
                               (course_id, period_id, instructor_id, section, capacity)
                               VALUES (?, ?, ?, ?, 40)""",
                            (item[0], period_id, instructor_id, section)
                        )

            conn.execute(
                """INSERT OR IGNORE INTO instructors
                   (employee_id, full_name, department_id, specialization)
                   VALUES ('DEMO-INS-001','Sample AI Instructor',?,'Artificial Intelligence')""",
                (department_id,)
            )
            for room, building, capacity in [
                ("Room 101","Main Building",40),
                ("Room 102","Main Building",40),
                ("Computer Lab 1","ICT Building",30),
                ("Exam Hall 1","Main Building",120),
            ]:
                conn.execute(
                    "INSERT OR IGNORE INTO classrooms(room_name,building,capacity) VALUES (?,?,?)",
                    (room,building,capacity)
                )

if __name__ == "__main__":
    seed()
    print("Database seeded with the supplied curriculum.")
    print("Year 1 remains empty: no Year 1 course list was supplied.")
