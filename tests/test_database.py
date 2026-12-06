
import sqlite3

from database.database import Database
from models.user import Admin, Student

db = Database()
db.create_tables()

print("\n===== ADD SECOND STUDENT TEST =====")

second_student = Student(
    "Second Student",
    "ANOTHER/STUDENT/001",
    "Testing",
    1,
    1,
    "A",
    "ACTIVE"
)

try:
    db.add_student(second_student)
    print("Second student added successfully!")

except sqlite3.IntegrityError:
    print("Second student already exists.")


print("\n===== UPDATE TELEGRAM TEST =====")

update_result = db.update_student_telegram(
    "TTBR/0038/18",
    555666777
)

updated_student = db.get_student("TTBR/0038/18")

print("Update successful:", update_result)
print("Telegram ID:", updated_student.telegram_id if updated_student else None)


print("\n===== EXISTING STUDENT TEST =====")

existing_result = db.update_student_telegram(
    "TTBR/0038/18",
    555666777
)

print("Result:", existing_result)


print("\n===== MISSING STUDENT TEST =====")

missing_result = db.update_student_telegram(
    "UNKNOWN/000",
    111222333
)

print("Result:", missing_result)


print("\n===== DUPLICATE TELEGRAM TEST =====")

try:
    db.update_student_telegram(
        "ANOTHER/STUDENT/001",
        555666777
    )

    print("Duplicate Telegram ID was accepted!")

except sqlite3.IntegrityError:
    print("Duplicate Telegram ID rejected!")


result = db.connection.execute("""
    PRAGMA table_info(verification_codes);
""")

columns = result.fetchall()

for column in columns:
    print(column[1])


print("\n===== VERIFICATION CODE TEST =====")

db.save_verification_code(
    "TTBR/0038/18",
    "482913",
    "2026-11-07 21:15:00"
)

saved_code = db.get_verification_code("TTBR/0038/18")

print("Saved verification code:", saved_code)


print("\n===== DELETE VERIFICATION CODE TEST =====")

db.delete_verification_code("TTBR/0038/18")

deleted_code = db.get_verification_code("TTBR/0038/18")

print("Code after deletion:", deleted_code)


db.close()
