from database.database import Database
from models.user import Student, Admin
from pathlib import Path

# Fix: Target registrar.db instead of mock_registrar.db
database_path = Path(__file__).resolve().parent / "registrar.db"

db = Database(database_path)
db.create_tables()

student = Student(
    "Abebe Kebede",
    "TEST/001",
    "Cyber Security",
    1,
    1,
    "A",
    "ACTIVE",
    email="abebe@example.com"
)

db.save_student(student)  # Use save_student to handle upserts safely

admin = Admin(
    1,
    "Test Admin",
    ["Cyber Security"],
    999888777
)

db.add_admin(admin)

saved_student = db.get_student("TEST/001")
saved_admin = db.get_admin(999888777)

print(saved_student.full_name if saved_student else "Student not found")
print(saved_admin.full_name if saved_admin else "Admin not found")

db.close()