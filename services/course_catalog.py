"""Read-only curriculum filtering and display helpers."""

from config import MAX_YEAR
def _text(value):
    """Call the value if it is a method, then convert it to a string."""
    return str(value() if callable(value) else value)

def filter_courses(courses, year=None, semester=None, section=None):
    return [c for c in courses if (year is None or c.year == year)
            and (semester is None or c.semester == semester)
            and (section is None or c.section == section.upper())]


def courses_table(courses):
    columns = ['No.', 'Code', 'Title', 'CH', 'Yr', 'Sem', 'Sec', 'Instructor', 'Schedule', 'Status', 'Seats']
    rows = [[str(i), _text(c.code), _text(c.title), _text(c.credits), _text(c.year),
             _text(c.semester), _text(c.section), _text(c.instructor),
             _text(c.schedule), _text(c.status),
             f'{_text(c.enrolled)}/{_text(c.capacity)}'] for i, c in enumerate(courses, 1)]
    widths = [max([len(h)] + [len(row[i]) for row in rows]) for i, h in enumerate(columns)]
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
