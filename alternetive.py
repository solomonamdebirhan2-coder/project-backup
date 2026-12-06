 # Allowed values for a course status. YOU CAN ADD more, e.g. "CANCELLED".
VALID_STATUSES = ("OPEN", "CLOSED")
MAX_YEAR = 4   # YOU CAN EDIT: number of study years


class Course:
    """A course that students can register for.

    ENCAPSULATION:
    - _enrolled (seat count) changes ONLY through enroll_one() / release_one().
    - _status changes ONLY through open_course() / close_course().
    """

    def init(self, code, title, credits, capacity, section,
                 schedule="TBA", instructor="TBA",
                 exam_date="TBA", assignment_due="TBA", status="OPEN",
                 year=1, semester=1):
        # ---------- RULE CHECKS ----------
        # YOU CAN: add more rules (e.g. code must not be empty).
        if credits <= 0:
            raise ValueError("Credits must be above 0")
        if capacity <= 0:
            raise ValueError("Capacity must be above 0")
        if status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {VALID_STATUSES}")
        # Year and semester rules (from your own validate()).
        # YOU CAN: change MAX_YEAR if your institute has 5 years.
        if type(year) is not int or not 1 <= year <= MAX_YEAR:
            raise ValueError(f"Year must be between 1 and {MAX_YEAR}")
        if type(semester) is not int or semester not in (1, 2):
            raise ValueError("Semester must be 1 or 2")

        # ---------- PUBLIC DATA ----------
        self.code = code                  # e.g. "CS101"
        self.title = title                # e.g. "Intro to Programming"
        self.credits = credits            # e.g. 3
        self.capacity = capacity          # max seats, e.g. 30
        self.section = section            # e.g. "A"
        self.year = year                  # 1 to 4
        self.semester = semester          # 1 or 2

        # ---------- NEW OPTIONAL DATA (all have defaults = "TBA") ----------
        # Defaults keep teammates' old Course(...) calls working.
        # YOU CAN: use any text now. Later you may switch to datetime.date.
        self.schedule = schedule          # e.g. "Mon/Wed 09:00-10:30"
        self.instructor = instructor      # e.g. "Dr. Ahmed"
        self.exam_date = exam_date        # e.g. "2026-12-15"
        self.assignment_due = assignment_due  # e.g. "2026-12-01"

        # ---------- PRIVATE DATA ----------
        self._enrolled = 0
        self._status = status

    # ---------- READ-ONLY ACCESS ----------
    @property
    def enrolled(self):
        """Read-only seat count."""
        return self._enrolled

    @property
    def status(self):
        """Read-only. course.status = "CLOSED" raises AttributeError.
        Use close_course() / open_course() instead."""
        return self._status

    # ---------- STATUS BEHAVIOUR ----------
    def is_open(self):
        """True if the course accepts registrations."""
        return self._status == "OPEN"

    def open_course(self):
        """Admin reopens the course."""
        self._status = "OPEN"

    def close_course(self):
        """Admin closes the course. The service will refuse new registrations."""
        self._status = "CLOSED"

    def can_register(self):
        """One question for the service: open AND has a free seat?
        YOU CAN: use this in RegistrationService.register() later."""
        return self.is_open() and self.has_free_seat()

    # ---------- SEAT BEHAVIOUR ----------
    def has_free_seat(self):
        return self._enrolled < self.capacity

    def enroll_one(self):
        if not self.has_free_seat():
            raise ValueError("Course is full")
        self._enrolled += 1

    def release_one(self):
        if self._enrolled == 0:
            raise ValueError("Nobody is enrolled")
        self._enrolled -= 1

    def str(self):
        return f"{self.code} - {self.title} ({self.credits} cr, section {self.section})"
    def filter_courses(courses, year=None, semester=None, section=None):
        """Return only the courses that match the choices.
         None means "do not filter on this".
        NOTE: in Week 3 this moves into RegistrationService.
        """
    result = []
    for c in courses:
        if year is not None and c.year != year:
            continue
        if semester is not None and c.semester != semester:
            continue
        if section is not None and c.section != section:
            continue
        result.append(c)
    return result


def courses_table(courses):
    """Bordered text table with ALL course attributes.
    YOU CAN: edit COLUMNS to add, remove or reorder columns.
    Each column = (header, function that reads the value from a course).
    """
    COLUMNS = [
        ("Code", lambda c: c.code),
        ("Title", lambda c: c.title),
        ("Cr Hr", lambda c: c.credits),
        ("Sec", lambda c: c.section),
        ("Instructor", lambda c: c.instructor),
        ("Schedule", lambda c: c.schedule),
        ("Exam", lambda c: c.exam_date),
        ("Assignment", lambda c: c.assignment_due),
        ("Status", lambda c: c.status),                      # property: no ()
        ("Seats", lambda c: f"{c.enrolled}/{c.capacity}"),   # property: no ()
    ]

    headers = ["No."] + [h for h, _ in COLUMNS]
    rows = [[str(n)] + [str(get(c)) for _, get in COLUMNS]
            for n, c in enumerate(courses, 1)]
    # Auto width: the longest text in each column.
    widths = [max(len(headers[i]), max((len(r[i]) for r in rows), default=0))
              for i in range(len(headers))]

    def fmt(cells):
        return "| " + " | ".join(x.ljust(w) for x, w in zip(cells, widths)) + " |"

    border = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    return "\n".join([border, fmt(headers), border,
                      *[fmt(r) for r in rows], border])


def curriculum_view(courses, year, semester, section=None):
    """Title + table + total credit hours for the chosen year/semester/section.
    Returns TEXT (never prints), so the bot layer can send it.
    """
    chosen = filter_courses(courses, year, semester, section)
    where = f"=== YEAR {year} - SEMESTER {semester}"
    if section:
        where += f" - SECTION {section}"
    where += " ==="
    if not chosen:
        return f"{where}\nNo courses found."
    # Count each course code once: sections A and B of the same course
    # are the SAME subject, so its credits must not be added twice.
    unique = {c.code: c.credits for c in chosen}
    total = sum(unique.values())
    return f"{where}\n{courses_table(chosen)}\nTotal credit hours: {total}"


# =====================================================================
# SAMPLE DATA + DEMO  (fake data for testing)
# When you push to Git: move everything below this line into
# demo_curriculum.py. models/course.py must contain only the code above.
# =====================================================================
# YOU CAN EDIT: any value. Unknown date? Use "TBA".
sample_courses = [
    Course("AI2010", "Fundamental AI", 3, 30, "A", year=2, semester=1,
           schedule="Mon 08:00 AM", instructor="Dr. Ahmed",
           exam_date="2026-12-15", assignment_due="2026-12-01"),
    Course("AI2020", "OOP", 2, 30, "A", year=2, semester=1,
           schedule="Tue 10:00 AM", instructor="Dr. Mekelya",
           exam_date="TBA", assignment_due="TBA"),
    Course("AI2020", "OOP", 2, 25, "B", year=2, semester=1,
           schedule="Tue 01:00 PM", instructor="Kasye",
           exam_date="TBA", assignment_due="TBA"),
    Course("AI2030", "Database", 3, 30, "A", year=2, semester=1,
           schedule="Wed 09:00 AM", instructor="As. Prof",
           exam_date="TBA", assignment_due="TBA"),
    Course("AI2040", "Algebra", 4, 40, "A", year=2, semester=1,
    schedule="Thu 08:00 AM", instructor="Dr. Lieilna",
           exam_date="TBA", assignment_due="TBA"),
    Course("AI2050", "Python", 3, 30, "A", year=2, semester=2,
           schedule="Mon 10:00 AM", instructor="Kasye",
           exam_date="TBA", assignment_due="TBA"),
    Course("AI2060", "Data Science", 4, 30, "A", year=2, semester=2,
           schedule="Tue 08:00 AM", instructor="Dr. Husen",
           exam_date="TBA", assignment_due="TBA"),
    Course("AI1010", "Probability", 3, 50, "A", year=1, semester=1,
           schedule="Sun 08:00 AM", instructor="Dr. Dawit",
           exam_date="TBA", assignment_due="TBA"),
]


if name == "main":
    # YOU CAN EDIT: year (1-4), semester (1 or 2), section ("A", "B" or None = all)
    print(curriculum_view(sample_courses, year=2, semester=1))