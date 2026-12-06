
from database.database import Database
from services.auth_service import AuthService
from models.user import Student
from datetime import datetime, timedelta


db = Database()
db.create_tables()

auth = AuthService(db)

student = Student(
    "Test Student",
    "TEST/001",
    "Artificial Intelligence",
    1,
    1,
    "A",
    "ACTIVE",
    email="test@example.com"
)

if db.get_student("TEST/001") is None:
    db.add_student(student)


print("\n===== TEST 1: REQUEST VERIFICATION CODE =====")

db.update_student_telegram("TEST/001", None)
db.delete_verification_code("TEST/001")

request_result = auth.request_verification_code("TEST/001")

print("Verification request:", request_result)

saved_code = db.get_verification_code("TEST/001")
print("Code saved in database:", saved_code is not None)


print("\n===== TEST 2: SUCCESSFUL ACCOUNT LINKING =====")

email, new_code = request_result

result = auth.link_account(
    888777666,
    "TEST/001",
    new_code
)

updated_student = db.get_student("TEST/001")

print("Account linking result:", result)
print("Student Telegram ID:", updated_student.telegram_id)
print("Verification code deleted:", db.get_verification_code("TEST/001") is None)


print("\n===== TEST 3: INCORRECT VERIFICATION CODE =====")

db.update_student_telegram("TEST/001", None)
db.save_verification_code(
    "TEST/001",
    "123456",
    (datetime.now() + timedelta(minutes=5)).isoformat()
)

result = auth.link_account(
    888777666,
    "TEST/001",
    "999999"
)

updated_student = db.get_student("TEST/001")

print("Account linking result:", result)
print("Student Telegram ID:", updated_student.telegram_id)


print("\n===== TEST 4: EXPIRED VERIFICATION CODE =====")

db.update_student_telegram("TEST/001", None)

expired_time = (
    datetime.now() - timedelta(minutes=5)
).isoformat()

db.save_verification_code(
    "TEST/001",
    "123456",
    expired_time
)

result = auth.link_account(
    888777666,
    "TEST/001",
    "123456"
)

updated_student = db.get_student("TEST/001")

print("Account linking result:", result)
print("Student Telegram ID:", updated_student.telegram_id)


print("\n===== TEST 5: ALREADY LINKED ACCOUNT =====")

db.update_student_telegram("TEST/001", 777888999)

db.save_verification_code(
    "TEST/001",
    "123456",
    (datetime.now() + timedelta(minutes=5)).isoformat()
)

result = auth.link_account(
    888777666,
    "TEST/001",
    "123456"
)

updated_student = db.get_student("TEST/001")

print("Account linking result:", result)
print("Student Telegram ID:", updated_student.telegram_id)


print("\n===== TEST 6: DUPLICATE TELEGRAM ID =====")

db.update_student_telegram("TEST/001", None)

db.save_verification_code(
    "TEST/001",
    "123456",
    (datetime.now() + timedelta(minutes=5)).isoformat()
)

result = auth.link_account(
    555666777,
    "TEST/001",
    "123456"
)

updated_student = db.get_student("TEST/001")

print("Account linking result:", result)
print("Student Telegram ID:", updated_student.telegram_id)


print("\n===== TEST 7: SUCCESSFUL ACCOUNT UNLINKING =====")

db.update_student_telegram("TEST/001", 888777666)

result = auth.unlink_account(888777666)

updated_student = db.get_student("TEST/001")

print("Account unlinking result:", result)
print("Student Telegram ID:", updated_student.telegram_id)


print("\n===== TEST 8: UNKNOWN TELEGRAM ID =====")

result = auth.unlink_account(111222333)

print("Account unlinking result:", result)


print("\n===== TESTING COMPLETED =====")

db.update_student_telegram("TEST/001", None)
db.delete_verification_code("TEST/001")
db.connection.close()
