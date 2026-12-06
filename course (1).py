"""Member C: functional academic course prototype. Python 3.10+.
Run: python course.py       Tests: python course.py test
Sample curriculum is illustrative; replace with officially approved records.
"""
import json
import sys
import unittest
from pathlib import Path

MAX_YEAR = 4
MAX_CREDITS = 18
DATA_FILE = Path(__file__).with_name('course_state.json')


class Course:
    """One course offering (code + section); seat/status changes use methods."""
    def __init__(self, code, title, credits, capacity, section, schedule='TBA',
                 instructor='TBA', exam_date='TBA', assignment_due='TBA',
                 status='OPEN', year=1, semester=1, coordinator='TBA',
                 materials=None, description='', prerequisites=None, enrolled=0):
        for name, value in [('code', code), ('title', title), ('section', section)]:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'{name} cannot be empty')
        if type(credits) is not int or credits <= 0:
            raise ValueError('Credits must be a positive integer')
        if type(capacity) is not int or capacity <= 0:
            raise ValueError('Capacity must be a positive integer')
        if type(year) is not int or not 1 <= year <= MAX_YEAR:
            raise ValueError(f'Year must be 1-{MAX_YEAR}')
        if type(semester) is not int or semester not in (1, 2):
            raise ValueError('Semester must be 1 or 2')
        if status not in ('OPEN', 'CLOSED'):
            raise ValueError('Status must be OPEN or CLOSED')
        if type(enrolled) is not int or not 0 <= enrolled <= capacity:
            raise ValueError('Invalid enrolled seat count')
        self.code, self.title = code.strip().upper(), title.strip()
        self.credits, self.capacity = credits, capacity
        self.section = section.strip().upper()
        self.year, self.semester = year, semester
        self.schedule, self.instructor = schedule, instructor
        self.exam_date, self.assignment_due = exam_date, assignment_due
        self.coordinator, self.description = coordinator, description
        self.materials = list(materials or [])
        self.prerequisites = [x.strip().upper() for x in (prerequisites or [])]
        if self.code in self.prerequisites:
            raise ValueError('Course cannot require itself')
        self._status, self._enrolled = status, enrolled

    @property
    def key(self):
        return f'{self.code}:{self.section}'

    @property
    def enrolled(self):
        return self._enrolled

    @property
    def status(self):
        return self._status

    @property
    def seats_left(self):
        return self.capacity - self._enrolled

    def is_open(self):
        return self._status == 'OPEN'

    def has_free_seat(self):
        return self.seats_left > 0

    def can_register(self):
        return self.is_open() and self.has_free_seat()

    def open_course(self):
        self._status = 'OPEN'

    def close_course(self):
        self._status = 'CLOSED'

    def enroll_one(self):
        if not self.can_register():
            raise ValueError('Course is closed or full')
        self._enrolled += 1

    def release_one(self):
        if not self._enrolled:
            raise ValueError('Nobody is enrolled')
        self._enrolled -= 1

    def add_material(self, material):
        if not isinstance(material, str) or not material.strip():
            raise ValueError('Material cannot be empty')
        if material.strip() not in self.materials:
            self.materials.append(material.strip())

    def prerequisites_met(self, completed):
        done = {x.strip().upper() for x in completed}
        return all(x in done for x in self.prerequisites)

    def to_dict(self):
        return dict(code=self.code, title=self.title, credits=self.credits,
                    capacity=self.capacity, section=self.section,
                    schedule=self.schedule, instructor=self.instructor,
                    exam_date=self.exam_date, assignment_due=self.assignment_due,
                    status=self.status, year=self.year, semester=self.semester,
                    coordinator=self.coordinator, materials=self.materials[:],
                    description=self.description, prerequisites=self.prerequisites[:],
                    enrolled=self.enrolled)

    @classmethod
    def from_dict(cls, data):
        return cls(**data)

    def details(self):
        return (f'Code: {self.code} | {self.title}\nYear {self.year}, Semester {self.semester}, '
                f'Section {self.section}\nCredits: {self.credits} | Status: {self.status}\n'
                f'Seats: {self.enrolled}/{self.capacity} (left: {self.seats_left})\n'
                f'Instructor: {self.instructor}\nCoordinator: {self.coordinator}\n'
                f'Schedule: {self.schedule}\nExam: {self.exam_date}\n'
                f'Assignment: {self.assignment_due}\n'
                f'Prerequisites: {", ".join(self.prerequisites) or "None"}\n'
                f'Materials: {", ".join(self.materials) or "None"}\n'
                f'Description: {self.description or "N/A"}')

    def __str__(self):
        return f'{self.key} - {self.title} ({self.credits} CH; {self.status}; {self.seats_left} free)'


def filter_courses(courses, year=None, semester=None, section=None):
    return [c for c in courses if (year is None or c.year == year)
            and (semester is None or c.semester == semester)
            and (section is None or c.section == section.upper())]


def courses_table(courses):
    columns = ['No.', 'Code', 'Title', 'CH', 'Yr', 'Sem', 'Sec', 'Instructor', 'Schedule', 'Status', 'Seats']
    rows = [[str(i), c.code, c.title, str(c.credits), str(c.year), str(c.semester),
             c.section, c.instructor, c.schedule, c.status,
             f'{c.enrolled}/{c.capacity}'] for i, c in enumerate(courses, 1)]
    widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(columns)]
    border = '+-' + '-+-'.join('-' * w for w in widths) + '-+'
    fmt = lambda cells: '| ' + ' | '.join(str(v).ljust(w) for v, w in zip(cells, widths)) + ' |'
    return '\n'.join([border, fmt(columns), border, *(fmt(row) for row in rows), border])


def credit_total(courses):
    unique = {}
    for c in courses:
        if c.code in unique and unique[c.code] != c.credits:
            raise ValueError(f'Conflicting credit values for {c.code}')
        unique[c.code] = c.credits
    return sum(unique.values())


def curriculum_view(courses, year, semester, section=None):
    chosen = filter_courses(courses, year, semester, section)
    heading = f'=== YEAR {year} - SEMESTER {semester}' + (f' - SECTION {section}' if section else '') + ' ==='
    return heading + ('\n' + courses_table(chosen) + f'\nTotal credit hours: {credit_total(chosen)}'
                      if chosen else '\nNo courses found.')


def year_view(courses, year, section=None):
    chosen = filter_courses(courses, year=year, section=section)
    return '\n\n'.join(curriculum_view(courses, year, s, section) for s in (1, 2)) + f'\nYEAR {year} TOTAL: {credit_total(chosen)} credit hours'


def full_curriculum_view(courses, section=None):
    chosen = filter_courses(courses, section=section)
    return '\n\n'.join(year_view(courses, y, section) for y in range(1, MAX_YEAR + 1)) + f'\nGRAND TOTAL: {credit_total(chosen)} credit hours'


# The rows below are the sample data supplied by Member C, NOT verified registrar data.
ROWS = [
 ('AI1010','Probability',3,50,'A',1,1,'Sun 08:00 AM','Dr. Dawit'),
 ('AI1020','Intro to Computing',3,50,'A',1,1,'Mon 10:00 AM','Dr. Omar'),
 ('AI1030','Calculus I',4,50,'A',1,1,'Tue 08:00 AM','Dr. Ali'),
 ('AI1040','Programming I',3,50,'A',1,2,'Sun 10:00 AM','Kasye'),
 ('AI1050','Linear Algebra',3,50,'A',1,2,'Mon 08:00 AM','Dr. Lieilna'),
 ('AI1060','Discrete Math',3,50,'A',1,2,'Wed 10:00 AM','Dr. Ali'),
 ('AI2010','Fundamental AI',3,30,'A',2,1,'Mon 08:00 AM','Dr. Ahmed'),
 ('AI2020','OOP',2,30,'A',2,1,'Tue 10:00 AM','Dr. Mekelya'),
 ('AI2020','OOP',2,25,'B',2,1,'Tue 01:00 PM','Kasye'),
 ('AI2030','Database',3,30,'A',2,1,'Wed 09:00 AM','As. Prof'),
 ('AI2040','Algebra',4,40,'A',2,1,'Thu 08:00 AM','Dr. Lieilna'),
 ('AI2050','Python',3,30,'A',2,2,'Mon 10:00 AM','Kasye'),
 ('AI2060','Data Science',4,30,'A',2,2,'Tue 08:00 AM','Dr. Husen'),
 ('AI2070','Statistics',3,30,'A',2,2,'Thu 10:00 AM','Dr. Dawit'),
 ('AI3010','Machine Learning',4,30,'A',3,1,'Wed 11:00 AM','Dr. Ahmed'),
 ('AI3020','Algorithms',3,30,'A',3,1,'Mon 02:00 PM','Dr. Omar'),
 ('AI3030','Operating Systems',3,30,'A',3,1,'Tue 02:00 PM','Dr. Husen'),
 ('AI3040','Deep Learning',4,30,'A',3,2,'Sun 11:00 AM','Dr. Ahmed'),
 ('AI3050','NLP',3,30,'A',3,2,'Mon 11:00 AM','Dr. Mekelya'),
 ('AI3060','Computer Vision',3,30,'A',3,2,'Thu 02:00 PM','Dr. Husen'),
 ('AI4010','Reinforcement Learning',3,25,'A',4,1,'Sun 02:00 PM','Dr. Ahmed'),
 ('AI4020','AI Ethics',2,25,'A',4,1,'Tue 11:00 AM','Dr. Dawit'),
 ('AI4030','Capstone I',3,25,'A',4,1,'Wed 02:00 PM','Dr. Omar'),
 ('AI4040','Capstone II',4,25,'A',4,2,'Mon 09:00 AM','Dr. Omar'),
 ('AI4050','Big Data',3,25,'A',4,2,'Tue 09:00 AM','Dr. Husen'),
 ('AI4060','Internship',3,25,'A',4,2,'Fri 09:00 AM','As. Prof'),
]


def build_sample_courses():
    return [Course(code, title, cr, cap, sec, year=year, semester=sem,
                   schedule=sched, instructor=instr)
            for code, title, cr, cap, sec, year, sem, sched, instr in ROWS]


class AcademicSystem:
    """Demo service: student records and course offerings; JSON persistence."""
    def __init__(self, courses=None, students=None):
        self.courses = {c.key: c for c in (courses if courses is not None else build_sample_courses())}
        self.students = students if students is not None else {}

    def student(self, student_id):
        sid = student_id.strip().upper()
        if not sid:
            raise ValueError('Student ID required')
        if sid not in self.students:
            raise ValueError('Student ID not found; create a demo profile first')
        return self.students[sid]

    def add_student(self, sid, name, year, semester, section):
        sid = sid.strip().upper()
        if not sid or not name.strip() or sid in self.students:
            raise ValueError('Invalid or duplicate student ID/name')
        if type(year) is not int or not 1 <= year <= MAX_YEAR or semester not in (1, 2):
            raise ValueError('Invalid year or semester')
        self.students[sid] = dict(name=name.strip(), year=year, semester=semester,
                                  section=section.upper(), status='ACTIVE',
                                  completed=[], registrations=[])

    def register(self, sid, key):
        s = self.student(sid)
        key = key.strip().upper()
        c = self.courses.get(key)
        if not c:
            raise ValueError('Course offering not found (use CODE:SECTION)')
        if s['status'] != 'ACTIVE':
            raise ValueError('Student is not active')
        if (c.year, c.semester) != (s['year'], s['semester']):
            raise ValueError('Course is outside your academic year/semester')
        if c.section != s['section']:
            raise ValueError('Course belongs to another section')
        if any(self.courses[k].code == c.code for k in s['registrations']):
            raise ValueError('Already registered for this subject')
        if not c.prerequisites_met(s['completed']):
            raise ValueError('Missing prerequisite course(s)')
        if self.total_registered(sid) + c.credits > MAX_CREDITS:
            raise ValueError(f'Registration exceeds {MAX_CREDITS} credit hours')
        c.enroll_one()
        s['registrations'].append(key)
        return f'Registered: {c.title} ({c.credits} CH). Total: {self.total_registered(sid)} CH'

    def drop(self, sid, key):
        s = self.student(sid)
        key = key.strip().upper()
        if s['status'] != 'ACTIVE':
            raise ValueError('Student is not active')
        if key not in s['registrations']:
            raise ValueError('You are not registered for this offering')
        self.courses[key].release_one()
        s['registrations'].remove(key)
        return f'Dropped {key}. Total: {self.total_registered(sid)} CH'

    def total_registered(self, sid):
        return sum(self.courses[k].credits for k in self.student(sid)['registrations'])

    def slip(self, sid):
        s = self.student(sid)
        selected = [self.courses[k] for k in s['registrations']]
        return (f"REGISTRATION SLIP\nID: {sid.upper()} | Name: {s['name']}\n"
                f"Year {s['year']} / Semester {s['semester']} / Section {s['section']}\n"
                + (courses_table(selected) if selected else 'No registered courses')
                + f'\nRegistered credits: {self.total_registered(sid)}/{MAX_CREDITS}')

    def schedule(self, sid):
        s = self.student(sid)
        selected = [self.courses[k] for k in s['registrations']]
        return ('MY SCHEDULE\n' + '\n'.join(f'{c.schedule}: {c.code} {c.title} ({c.section})'
                                              for c in selected)) if selected else 'No registered schedule'

    def save(self, path=DATA_FILE):
        data = {'courses': [c.to_dict() for c in self.courses.values()], 'students': self.students}
        path = Path(path)
        temp = path.with_suffix(path.suffix + '.tmp')
        temp.write_text(json.dumps(data, indent=2), encoding='utf-8')
        temp.replace(path)

    @classmethod
    def load(cls, path=DATA_FILE):
        path = Path(path)
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding='utf-8'))
        system = cls([Course.from_dict(x) for x in data['courses']], data['students'])
        if len(system.courses) != len(data['courses']):
            raise ValueError('Duplicate course offerings in saved data')
        counts = {key: 0 for key in system.courses}
        for sid, s in system.students.items():
            if len(s['registrations']) != len(set(s['registrations'])):
                raise ValueError(f'Duplicate registrations for {sid}')
            for key in s['registrations']:
                if key not in counts:
                    raise ValueError(f'Unknown offering {key} for {sid}')
                counts[key] += 1
        for key, count in counts.items():
            if system.courses[key].enrolled != count:
                raise ValueError(f'Seat count inconsistent for {key}')
        return system


def ask_number(prompt, allowed):
    allowed = tuple(allowed)
    while True:
        answer = input(prompt).strip()
        if answer.isdigit() and int(answer) in allowed:
            return int(answer)
        print('Choose one of:', ', '.join(map(str, allowed)))


def choose_course(items):
    if not items:
        print('No matching courses.')
        return None
    for i, c in enumerate(items, 1):
        print(f'{i}. {c}')
    print('0. Cancel')
    n = ask_number('Select course: ', range(len(items) + 1))
    return items[n - 1] if n else None


def ask_section(courses):
    sections = sorted({c.section for c in courses})
    print('0. All sections')
    for i, section in enumerate(sections, 1):
        print(f'{i}. Section {section}')
    choice = ask_number('Section: ', range(len(sections) + 1))
    return sections[choice - 1] if choice else None


def main():
    try:
        system = AcademicSystem.load()
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
        print(f'Cannot load saved data: {exc}. Fix or back up {DATA_FILE}; no reset performed.')
        return
    sid = None
    while True:
        print('\n=== MEMBER C: ACADEMIC COURSE SYSTEM ===')
        print('1 Semester curriculum | 2 Full year | 3 All years | 4 Course details')
        print('5 Create demo student | 6 Select student | 7 Register course | 8 Drop course')
        print('9 My slip | 10 My schedule | 11 Admin: open/close course')
        print('12 Admin: update course details | 13 Search courses | 0 Exit')
        print('Current student:', sid or 'None')
        choice = ask_number('Choice: ', range(14))
        if choice == 0:
            print('Goodbye.'); return
        try:
            courses = list(system.courses.values())
            if choice in (1, 2, 3):
                year = ask_number(f'Year (1-{MAX_YEAR}): ', range(1, MAX_YEAR + 1)) if choice != 3 else None
                sem = ask_number('Semester (1 or 2): ', (1, 2)) if choice == 1 else None
                section = ask_section(courses)
                print(curriculum_view(courses, year, sem, section) if choice == 1 else
                      year_view(courses, year, section) if choice == 2 else
                      full_curriculum_view(courses, section))
            elif choice == 4:
                c = choose_course(courses)
                if c: print(c.details())
            elif choice == 5:
                new_id = input('Student ID: ')
                name = input('Student name: ')
                year = ask_number('Year: ', range(1, MAX_YEAR + 1))
                sem = ask_number('Semester: ', (1, 2))
                sec = ask_section(courses)
                if not sec: raise ValueError('Choose a specific section')
                system.add_student(new_id, name, year, sem, sec)
                sid = new_id.strip().upper()
                system.save(); print('Demo student created and selected.')
            elif choice == 6:
                new_id = input('Existing student ID: ').strip().upper()
                s = system.student(new_id)
                sid = new_id
                print(f"Selected: {s['name']}")
            elif choice in (7, 8, 9, 10):
                if not sid: print('Create or select a student first.'); continue
                s = system.student(sid)
                if choice == 7:
                    available = filter_courses(courses, s['year'], s['semester'], s['section'])
                    c = choose_course(available)
                    if c: print(system.register(sid, c.key)); system.save()
                elif choice == 8:
                    c = choose_course([system.courses[k] for k in s['registrations']])
                    if c: print(system.drop(sid, c.key)); system.save()
                elif choice == 9: print(system.slip(sid))
                else: print(system.schedule(sid))
            elif choice == 11:
                print('DEMO ADMIN MODE: no authentication; connect Member B AuthService before deployment.')
                c = choose_course(courses)
                if c:
                    n = ask_number('1 Open | 2 Close | 0 Cancel: ', (0, 1, 2))
                    if n == 1: c.open_course()
                    elif n == 2: c.close_course()
                    if n: system.save(); print('Updated:', c)
            elif choice == 12:
                print('DEMO ADMIN MODE: no authentication; connect Member B AuthService before deployment.')
                c = choose_course(courses)
                if c:
                    n = ask_number('1 Instructor | 2 Coordinator | 3 Schedule | 4 Exam | 5 Assignment | 6 Add material | 0 Cancel: ', range(7))
                    if n:
                        value = input('New value: ').strip()
                        if not value: raise ValueError('Value cannot be empty')
                        if n == 6: c.add_material(value)
                        else: setattr(c, {1:'instructor',2:'coordinator',3:'schedule',4:'exam_date',5:'assignment_due'}[n], value)
                        system.save(); print(c.details())
            elif choice == 13:
                term = input('Search code/title/instructor: ').strip().lower()
                found = [c for c in courses if term in (c.code + ' ' + c.title + ' ' + c.instructor).lower()]
                print(courses_table(found) if found else 'No matches.')
        except (ValueError, KeyError, OSError) as exc:
            print('Error:', exc)


class CourseTests(unittest.TestCase):
    def setUp(self):
        self.c = Course('CS101', 'Programming', 3, 2, 'A')

    def test_capacity(self):
        self.c.enroll_one(); self.c.enroll_one()
        self.assertFalse(self.c.can_register())
        with self.assertRaises(ValueError): self.c.enroll_one()
        self.c.release_one(); self.assertEqual(self.c.seats_left, 1)

    def test_encapsulation(self):
        with self.assertRaises(AttributeError): self.c.status = 'CLOSED'
        with self.assertRaises(AttributeError): self.c.enrolled = 100
        self.c.close_course(); self.assertFalse(self.c.can_register())

    def test_curriculum_sections_not_double_counted(self):
        a = Course('OOP', 'OOP', 2, 10, 'A', year=2)
        b = Course('OOP', 'OOP', 2, 10, 'B', year=2)
        self.assertEqual(credit_total([a, b]), 2)

    def test_register_drop_duplicate(self):
        system = AcademicSystem([self.c])
        system.add_student('S1', 'Test Student', 1, 1, 'A')
        system.register('S1', 'CS101:A')
        with self.assertRaisesRegex(ValueError, 'Already registered'):
            system.register('S1', 'CS101:A')
        self.assertEqual(self.c.enrolled, 1)
        system.drop('S1', 'CS101:A')
        self.assertEqual(self.c.enrolled, 0)

    def test_credit_limit(self):
        items = [Course(f'C{i}', f'Course {i}', 10, 5, 'A') for i in (1, 2)]
        system = AcademicSystem(items)
        system.add_student('S1', 'Student', 1, 1, 'A')
        system.register('S1', 'C1:A')
        with self.assertRaisesRegex(ValueError, '18 credit'):
            system.register('S1', 'C2:A')

    def test_round_trip(self):
        self.assertEqual(Course.from_dict(self.c.to_dict()).to_dict(), self.c.to_dict())

    def test_sample(self):
        self.assertEqual(len(build_sample_courses()), len(ROWS))
        self.assertEqual(full_curriculum_view(build_sample_courses()).count('=== YEAR'), 8)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1].lower() == 'test':
        unittest.main(argv=[sys.argv[0], '-v'])
    else:
        try:
            main()
        except (EOFError, KeyboardInterrupt):
            print('\nExited.')
