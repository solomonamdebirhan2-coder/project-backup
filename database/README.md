# Registrar Bot Database — supplied AI Technology curriculum

## Files
- `schema.sql`: relational SQLite schema.
- `database.py`: database access layer and curriculum browsing methods.
- `seed_official_curriculum.py`: loads the course list supplied by the user.
- `university.db`: created when the seed script runs.

## Run
Open PowerShell in this folder:

```powershell
python seed_official_curriculum.py
```

## Browse curriculum
```python
from database import Database

db = Database("university.db")
db.initialize()

# One semester
print(db.format_department_courses("AIT", year_level=2, semester=1))

# Both semesters of one academic year
print(db.format_department_courses("AIT", year_level=2))

# All available curriculum records
print(db.format_department_courses("AIT"))

db.close()
```

`get_department_courses()` returns rows suitable for Telegram keyboards or formatted screens.

## Data accuracy
The supplied curriculum contains records for Years 2, 3 and 4 (six semesters),
37 course rows as displayed, with the elective code AITe.412x appearing in both
Year 4 semesters. Year 1 course records were not supplied, so Year 1 is left empty.
Course code spellings and credit values are preserved as supplied. The pasted
summary reports total 107 credits; the six semester totals add to 107.

## Notes for integration
This database module is a starter for review, not yet merged into the existing
registrar-bot repository. Check Member B's current database code and agree
method signatures before replacing files. The browsing feature is independent
of student registration, so a user can view the department curriculum without
being enrolled in a course.
